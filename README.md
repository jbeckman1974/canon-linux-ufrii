# Canon UFR II printer driver for openSUSE Tumbleweed

Install Canon’s **US-edition UFR II / UFRII LT Linux driver** on x86_64 Tumbleweed. The helper downloads the original RPM from Canon, verifies the archive and RPM, and installs it with the openSUSE libraries it needs. It supports imageCLASS, i-SENSYS, imageRUNNER and LBP printers, including the MF642Cdw, MF643Cdw and MF644Cdw. Find your printer in the [US model list](canon-linux-ufrii/MODELS.md). [Canon’s download page](https://support.canon.ca/article/0100923702)

## Install and configure

1. Run `opi canon-linux-ufrii`. If OPI is missing, install it with `sudo zypper install opi`. Select **home:JBinFla:canon-linux-ufrii** and keep the repository when prompted. Its OBS signing-key fingerprint is `B2F8 E24C 9F2D BF33 23FC 78CC B653 6BD8 4282 45CC`. [Verify the key on OBS](https://api.opensuse.org/public/source/home:JBinFla:canon-linux-ufrii/_keyinfo)
2. Finish any outstanding print jobs. Run **`sudo canon-linux-ufrii setup`** and review Canon’s terms. Canon’s installation restarts CUPS. Verify the installed release with `canon-linux-ufrii status`.
3. Run `lpstat -p`. For a **new printer**, run **`sudo cnsetuputil2`**, choose **Add**, then select the device and driver. If you already have a working US queue, keep it and print a test page. The MF642 US printer definition defaults to Letter. [Canon’s queue setup guide](https://oip.manual.canon/USRMA-0587-zz-DR-enGB/contents/dlu-inst-reg_utility.html)

## How updates reach your printer

GitHub Actions checks Canon’s North American release page weekly. For a newer compatible US driver, it updates the filename, download URL, checksums, version and model list. A disposable Tumbleweed VM tests installation, upgrade and virtual color and monochrome printing before the workflow commits the package metadata. Changed license terms or installer scripts, unexpected archive layouts and failed tests pause publication.

OBS builds and signs the helper from the GitHub packaging sources. Keep its repository enabled. When **you run `sudo zypper dup`**, a new helper queues the matching driver installation after the package transaction. Check completion with `canon-linux-ufrii status` or `journalctl -u canon-linux-ufrii-update.service`. The weekly upstream check runs on GitHub. [Release workflow](https://github.com/jbeckman1974/canon-linux-ufrii/actions/workflows/canon-release.yml) · [Package and recovery instructions](canon-linux-ufrii/README.md)

## Project links

* [JBinFla’s OBS home](https://build.opensuse.org/project/show/home:JBinFla)
* [Canon installer OBS project](https://build.opensuse.org/project/show/home:JBinFla:canon-linux-ufrii)
* [OBS package, sources and build results](https://build.opensuse.org/package/show/home:JBinFla:canon-linux-ufrii/canon-linux-ufrii)

Canon hosts the driver RPM and its license. The project's license files cover the community-maintained code. [Repository license](LICENSE) · [Packaged helper license](canon-linux-ufrii/LICENSE)
