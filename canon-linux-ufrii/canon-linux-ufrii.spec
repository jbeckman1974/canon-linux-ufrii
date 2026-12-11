Name:           canon-linux-ufrii
Version:        6.40.1
Release:        0
Summary:        Installer for Canon UFR II and UFRII LT US printer drivers
License:        MIT
URL:            https://build.opensuse.org/project/show/home:JBinFla:canon-linux-ufrii
Source0:        canon-linux-ufrii
Source1:        release.json
Source2:        canon-linux-ufrii-update.service
Source4:        README.md
Source5:        MODELS.md
Source6:        LICENSE
Source7:        check-upstream.py
BuildRequires:  systemd-rpm-macros
BuildRequires:  python3-base
BuildArch:      noarch
Requires:       python3-base >= 3.11
Requires:       ca-certificates
Requires:       curl
Requires:       rpm
Requires:       tar
Requires:       zypper
Requires:       systemd
Requires:       cups
Requires:       cups-client
Requires:       cups-filters
Requires:       ghostscript
Requires:       libgcrypt.so.20()(64bit)
Requires:       libjbig.so.2()(64bit)
Requires:       libjpeg.so.62()(64bit)
# Canon's x86_64 encoder dlopens the unversioned libjbig.so symlink.
# Tumbleweed only ships it in this package and does not index that file path.
Requires:       libjbig-devel(x86-64)
# Canon uses these two RPM dependency names on other distributions.
Provides:       jbigkit-libs
Provides:       libgcrypt

%description
Installs the US edition of Canon's Linux UFR II / UFRII LT driver from
Canon on openSUSE Tumbleweed. Includes a verified release manifest and
native dependencies for imageCLASS, i-SENSYS, imageRUNNER and LBP models.
Examples include the imageCLASS MF642Cdw, MF643Cdw and MF644Cdw family.
Run sudo canon-linux-ufrii setup to download and install the driver.

%prep
%build

%install
install -Dm0755 %{SOURCE0} %{buildroot}%{_bindir}/%{name}
install -Dm0644 %{SOURCE1} %{buildroot}%{_datadir}/%{name}/release.json
install -Dm0644 %{SOURCE2} %{buildroot}%{_unitdir}/%{name}-update.service
install -Dm0644 %{SOURCE4} %{buildroot}%{_docdir}/%{name}/README.md
install -Dm0644 %{SOURCE5} %{buildroot}%{_docdir}/%{name}/MODELS.md
install -Dm0644 %{SOURCE6} %{buildroot}%{_licensedir}/%{name}/LICENSE

%check
%{_bindir}/python3 -c 'import ast,sys; ast.parse(open(sys.argv[1]).read())' %{SOURCE0}
%{_bindir}/python3 -m json.tool %{SOURCE1} >/dev/null
%{_bindir}/python3 -c 'import ast,sys; ast.parse(open(sys.argv[1]).read())' %{SOURCE7}

%pre
%service_add_pre %{name}-update.service

%post
%service_add_post %{name}-update.service
if [ "$1" -gt 1 ] && [ -d /run/systemd/system ]; then
    # Retire the periodic timer from the initial test build.
    systemctl disable --now %{name}-update.timer >/dev/null 2>&1 || :
fi
if [ "$1" = 1 ]; then
    echo 'Install the Canon US driver with: sudo canon-linux-ufrii setup'
    echo 'Setup enables driver updates. Use --no-auto-updates for manual updates.'
fi

%preun
%service_del_preun %{name}-update.service

%postun
%service_del_postun_without_restart %{name}-update.service

%posttrans
# Let the host transaction release the Zypper lock before the worker installs.
if [ -d /run/systemd/system ] && [ -f /var/lib/canon-linux-ufrii/auto-enabled ]; then
    systemctl start --no-block %{name}-update.service || :
fi

%files
%{_bindir}/%{name}
%{_datadir}/%{name}
%{_unitdir}/%{name}-update.service
%doc %{_docdir}/%{name}
%license %{_licensedir}/%{name}

%changelog
