#!/usr/bin/env bash
# Run on an ephemeral Linux runner with QEMU, xorriso, SSH, curl and GnuPG.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
previous=${1:-"$root/canon-linux-ufrii/release.json"}
work=$(mktemp -d)
guest_pid=
cleanup() {
    if [[ -n $guest_pid ]]; then kill "$guest_pid" 2>/dev/null || true; wait "$guest_pid" 2>/dev/null || true; fi
    rm -rf -- "$work"
}
trap cleanup EXIT
cd "$work"
image=openSUSE-Tumbleweed-Minimal-VM.x86_64-Cloud.qcow2
download_opensuse() {
    local path=$1 output=$2 base
    for base in https://download.opensuse.org https://downloadcontent.opensuse.org; do
        if curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' \
            --connect-timeout 10 --max-time 300 --output "$output" "$base/$path"; then
            return 0
        fi
    done
    return 1
}
for file in "$image" "$image.sha256" "$image.sha256.asc"; do
    download_opensuse "tumbleweed/appliances/$file" "$file"
done
download_opensuse tumbleweed/repo/oss/repodata/repomd.xml.key distribution.key
mkdir -m 700 gpg
gpg --homedir gpg --batch --import distribution.key
gpg --homedir gpg --batch --status-fd 1 --verify "$image.sha256.asc" "$image.sha256" > signature
grep -F 'VALIDSIG AD485664E901B867051AB15F35A2F86E29B700A4 ' signature
sha256sum --check "$image.sha256"
qemu-img create -q -f qcow2 -F qcow2 -b "$work/$image" disk.qcow2 14G
ssh-keygen -qt ed25519 -N '' -f guest-key
printf '%s\n' '#cloud-config' 'disable_root: false' 'ssh_pwauth: false' 'users:' \
    '  - name: root' '    ssh_authorized_keys:' "      - $(cat guest-key.pub)" > user-data
printf 'instance-id: canon-ci\nlocal-hostname: canon-ci\n' > meta-data
xorriso -as mkisofs -quiet -output seed.iso -volid cidata -joliet -rock user-data meta-data
accel=(-accel tcg -cpu max)
if [[ -r /dev/kvm && -w /dev/kvm ]]; then accel=(-enable-kvm -cpu host); fi
port=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
qemu-system-x86_64 "${accel[@]}" -smp 2 -m 2048 -no-reboot -display none -monitor none \
    -serial file:console.log -drive file=disk.qcow2,if=virtio,format=qcow2 \
    -drive file=seed.iso,media=cdrom,readonly=on \
    -nic "user,model=virtio-net-pci,hostfwd=tcp:127.0.0.1:$port-:22" &
guest_pid=$!
options=(-i guest-key -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$work/known_hosts" -o ConnectTimeout=3 -o BatchMode=yes)
guest=(ssh "${options[@]}" -p "$port" root@127.0.0.1)
for ((i=0; i<100; i++)); do
    if "${guest[@]}" true 2>/dev/null; then break; fi
    sleep 3
done
"${guest[@]}" 'test "$(hostname)" = canon-ci && ! rpm -q cnrdrvcups-ufr2-us'
scp "${options[@]}" -P "$port" -r "$root/canon-linux-ufrii" "$root/automation/virtual-print.py" "$root/automation/test-first-setup.py" root@127.0.0.1:/tmp/
scp "${options[@]}" -P "$port" "$previous" root@127.0.0.1:/tmp/prior.json
"${guest[@]}" 'bash -se' <<'GUEST'
set -euo pipefail
zypper -n in --no-recommends rpm-build systemd-rpm-macros
cd /tmp/canon-linux-ufrii
rpmbuild -bb --define '_topdir /tmp/build' --define '_sourcedir /tmp/canon-linux-ufrii' canon-linux-ufrii.spec
helper=(/tmp/build/RPMS/noarch/*.rpm)
zypper -n in --no-recommends --allow-unsigned-rpm "${helper[0]}"
# Exercise the previous approved driver first, then deliver the candidate manifest via RPM.
cp /tmp/prior.json /usr/share/canon-linux-ufrii/release.json
printf 'yes\n' | python3 /tmp/test-first-setup.py >/tmp/setup.log 2>&1 || { tail -8 /tmp/setup.log; exit 1; }
systemctl start cups
lpadmin -p CanonVM -E -v socket://127.0.0.1:19100 -P /usr/share/cups/model/CNRCUPSMF642CZS.ppd \
    -o PageSize=Letter -o Duplex=DuplexNoTumble -o CNColorMode=mono
sha256sum /etc/cups/ppd/CanonVM.ppd >/tmp/original-queue
zypper -n in --force --allow-unsigned-rpm "${helper[0]}"
want=$(python3 -c 'import json; print(json.load(open("release.json"))["version_release"])')
for ((i=0; i<180; i++)); do
    if [[ $(rpm -q --qf '%{VERSION}-%{RELEASE}' cnrdrvcups-ufr2-us) == "$want" ]]; then break; fi
    sleep 2
done
test "$(rpm -q --qf '%{VERSION}-%{RELEASE}' cnrdrvcups-ufr2-us)" = "$want"
systemctl start canon-linux-ufrii-update.service
sha256sum -c /tmp/original-queue
python3 /tmp/virtual-print.py color mono
GUEST
