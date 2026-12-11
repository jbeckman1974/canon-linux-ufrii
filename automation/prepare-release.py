"""Prepare metadata for a compatible newer release from Canon's US listing."""

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile


PACKAGE = Path(__file__).resolve().parents[1] / "canon-linux-ufrii"
MANIFEST = PACKAGE / "release.json"
SPEC = PACKAGE / "canon-linux-ufrii.spec"
spec = importlib.util.spec_from_file_location("canon_listing", PACKAGE / "check-upstream.py")
listing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(listing)


def query(*args):
    return subprocess.check_output(args, text=True).strip()


def sha256(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def extract(bundle, member, path):
    if not member.isfile() or member.size > 128 * 1024 * 1024:
        raise ValueError("Unexpected vendor archive entry")
    with bundle.extractfile(member) as source, path.open("xb") as dest:
        shutil.copyfileobj(source, dest)


def model_index(rpm, temp, version):
    models = temp / "models"
    models.mkdir()
    command = subprocess.Popen(["rpm2cpio", rpm], stdout=subprocess.PIPE)
    try:
        subprocess.run(["cpio", "-id", "--quiet", "--no-absolute-filenames",
                        "./usr/share/cups/model/*.ppd"], cwd=models, stdin=command.stdout, check=True)
    finally:
        command.stdout.close()
        if command.wait():
            raise ValueError("Could not read vendor RPM payload")
    rows = []
    for ppd in (models / "usr/share/cups/model").glob("*.ppd"):
        if ppd.is_symlink() or not re.fullmatch(r"[a-zA-Z0-9_.-]+", ppd.name):
            raise ValueError("Unexpected printer definition name")
        match = re.search(rb'^\*NickName:\s*"([^"\r\n|]+)"', ppd.read_bytes(), re.M)
        if not match:
            raise ValueError(f"No model label in {ppd.name}")
        label = match[1].decode("latin1")
        if not re.fullmatch(r"[\w /().,+&:-]+", label):
            raise ValueError(f"Review the new model label in {ppd.name}")
        rows.append((label, ppd.name))
    if not any(p == "CNRCUPSMF642CZS.ppd" for _, p in rows):
        raise ValueError("MF642 US definition missing")
    rows.sort(key=lambda row: (row[0].casefold(), row[1]))
    header = (PACKAGE / "MODELS.md").read_text().split("| Model or family")[0]
    header = re.sub(r"US [0-9.-]+ x86_64 RPM supplies these \d+",
                    f"US {version} x86_64 RPM supplies these {len(rows)}", header, count=1)
    return header + "| Model or family | CUPS definition |\n|---|---|\n" + "".join(
        f"| {label} | `{name}` |\n" for label, name in rows)


def prepare(temp, exercise):
    old = json.loads(MANIFEST.read_text())
    archive = temp / "archive"
    with archive.open("wb") as out:
        url, digest = listing.fetch(listing.discover_url(), out)
    same = (url, digest) == (old["url"], old["archive_sha256"])
    if same and not exercise:
        print("Canon still serves the packaged release.")
        return False
    if not re.fullmatch(r"https://gdlp01\.c-wss\.com/gds/\d+/\d+/\d+/linux-UFRII-drv-v\d+-us-\d+\.tar\.gz", url):
        raise ValueError("Unexpected US archive name or location")
    with tarfile.open(archive, "r:gz") as bundle:
        rpms = [m for m in bundle if re.fullmatch(
            r"(?:\./)?linux-UFRII-drv-v\d+-us/x64/RPM/cnrdrvcups-ufr2-us-[\d.-]+\.x86_64\.rpm", m.name)]
        terms = [m for m in bundle if re.fullmatch(
            r"(?:\./)?linux-UFRII-drv-v\d+-us/Documents/us_eng/LICENSE-EN\.txt", m.name)]
        if len(rpms) != 1 or len(terms) != 1:
            raise ValueError("US RPM or license layout changed")
        rpm = temp / "new.rpm"
        license_file = temp / "terms"
        extract(bundle, rpms[0], rpm)
        extract(bundle, terms[0], license_file)
    if sha256(license_file) != old["terms_sha256"]:
        raise ValueError("Canon changed its license. Maintainer review required.")
    name, epoch, ver, rel, arch = query("rpm", "-qp", "--qf",
                                        "%{NAME} %{EPOCHNUM} %{VERSION} %{RELEASE} %{ARCH}", rpm).split()
    if (name, epoch, arch) != (old["name"], "0", "x86_64") or not re.fullmatch(
            r"\d+\.\d+-1\.\d+", f"{ver}-{rel}"):
        raise ValueError("Unexpected RPM identity or versioning")
    version = f"{ver}-{rel}"
    if Path(rpms[0].name).name != f"{name}-{version}.x86_64.rpm":
        raise ValueError("RPM filename disagrees with its header")
    new = dict(old, url=url, archive_sha256=digest, version_release=version,
               rpm_member=rpms[0].name, terms_member=terms[0].name, rpm_sha256=sha256(rpm))
    if same and new != old:
        raise ValueError("Pinned manifest and verified archive disagree")
    models = model_index(rpm, temp, version)
    if same:
        if models != (PACKAGE / "MODELS.md").read_text():
            raise ValueError("Generated US model index differs from the approved index")
        print("Current release passed candidate preparation.")
        return False
    if query("rpm", "--eval", f'%{{lua:print(rpm.vercmp("{version}","{old["version_release"]}"))}}') != "1":
        raise ValueError("A repack or downgrade needs maintainer review")
    previous = temp / "previous"
    with previous.open("wb") as out:
        if listing.fetch(old["url"], out) != (old["url"], old["archive_sha256"]):
            raise ValueError("Prior archive no longer matches the recorded hash")
    old_rpm = temp / "old.rpm"
    with tarfile.open(previous) as bundle:
        extract(bundle, bundle.getmember(old["rpm_member"]), old_rpm)
    if sha256(old_rpm) != old["rpm_sha256"] or query("rpm", "-qp", "--scripts", old_rpm) != query("rpm", "-qp", "--scripts", rpm):
        raise ValueError("Vendor installation scripts or previous RPM digest changed")
    for option in ("--triggers", "--filetriggers"):
        if query("rpm", "-qp", option, old_rpm) != query("rpm", "-qp", option, rpm):
            raise ValueError("Vendor RPM triggers changed")
    helper_version = ver + "." + str(int(rel.split(".")[1]))
    SPEC.write_text(re.sub(r"(?m)^Version:\s*\S+$", "Version:        " + helper_version, SPEC.read_text(), count=1))
    MANIFEST.write_text(json.dumps(new, indent=2) + "\n")
    (PACKAGE / "MODELS.md").write_text(models)
    readme = PACKAGE / "README.md"
    readme.write_text(readme.read_text().replace(old["url"], url).replace(old["version_release"], version))
    changes = PACKAGE / "canon-linux-ufrii.changes"
    stamp = datetime.now(timezone.utc).strftime("%a %b %d %H:%M:%S UTC %Y")
    changes.write_text(f"{'-' * 67}\n{stamp} - JBinFla <home:JBinFla@build.opensuse.org>\n\n"
                       f"- Update Canon US driver to {version}.\n\n" + changes.read_text())
    print(f"Prepared Canon US {version}.")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--exercise-current", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        prepare(Path(folder), args.exercise_current)
