# Canon UFR II for openSUSE Tumbleweed

This community installer retrieves Canon’s **US 6.40-1.01 x86_64** Linux driver directly from Canon. It installs the official Tumbleweed dependencies, checks the archive, RPM and license against reviewed SHA-256 digests, then offers the original vendor RPM to Zypper. The MF642Cdw, MF643Cdw and MF644Cdw share one printer definition with US Letter as its default. Other imageCLASS, i-SENSYS, imageRUNNER and LBP models are listed in the [US model index](MODELS.md). [Canon release page](https://support.canon.ca/article/0100923702) · [Original US archive](https://gdlp01.c-wss.com/gds/7/0100009237/25/linux-UFRII-drv-v640-us-01.tar.gz)

## Install

Once published, run `opi canon-linux-ufrii`. Select `home:JBinFla:canon-linux-ufrii`, compare the signing key with the OBS project key and keep the repository when prompted. Then run:

```sh
canon-linux-ufrii status
sudo canon-linux-ufrii setup
lpstat -p
```

Read Canon’s terms before typing `yes`. The vendor script restarts CUPS. Finish outstanding print jobs first. The installer saves the pre-install CUPS configuration in a root-only archive under `/var/lib/canon-linux-ufrii/`. For an upgrade, also keep the original RPM or a system snapshot.

Keep an existing working queue and print a test page using your normal application. For a new queue, run `sudo cnsetuputil2`, click **Add**, select your printer and model, then confirm color, paper size and duplex settings. [Canon printer registration guide](https://oip.manual.canon/USRMA-0587-zz-DR-enGB/contents/dlu-inst-reg_utility.html)

## Updates

Keep the repository after first-time setup. A normal `zypper dup` that installs a new helper RPM queues the matching driver update after the transaction. Zypper may return before that job finishes. The worker waits for the package-manager lock and retries a pending update if printing or the network is busy. Your computer has no periodic Canon release checker. Check the result with `journalctl -u canon-linux-ufrii-update.service`. For fully manual installation, use `sudo canon-linux-ufrii setup --no-auto-updates`. To follow RPM updates again, use `sudo canon-linux-ufrii setup --enable-updates`.

## Recovery

To return to a previous US release, run `sudo canon-linux-ufrii setup --no-auto-updates`, finish print jobs, and install your saved original RPM with `sudo zypper install --oldpackage ./previous-driver.rpm`. For an unsigned vendor RPM verified against your saved original, add `--allow-unsigned-rpm` to that command. Keep the helper installed for its library dependencies. Check the queue with `lpstat -p`. Its private pre-install configuration archive is available if settings need recovery.

For rollback to 5.80, preserve the existing `libxml2-2` package or a restorable snapshot. Current Tumbleweed repositories no longer supply its older ABI. The 5.80 vendor script launches a graphical setup utility and can report Zypper status 107 in a headless session. Verify the actual installed version with `rpm -q cnrdrvcups-ufr2-us` and exercise the existing queue.

## Checking for a new Canon release

The weekly GitHub workflow checks Canon, prepares compatible updates, exercises a Tumbleweed VM and sends successful packaging changes to OBS. For a manual lookup, run `python3 check-upstream.py` from the package sources as an ordinary user with Chromium or Google Chrome. Exit status 0 means the release still matches, 1 means there is a candidate, and 2 means Canon's listing or download could not be verified. [Workflow and release history](https://github.com/jbeckman1974/canon-linux-ufrii/actions/workflows/canon-release.yml)

## Licensing and distribution

The MIT license covers the community helper. Canon distributes its RPM, printer definitions and terms from its own servers. OBS carries the helper, model index and release metadata.
