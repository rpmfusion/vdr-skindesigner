%global sname   skindesigner
# The plugin ABI is expressed through vdr(abi); don't export private .so provides.
%global __provides_exclude_from ^%{vdr_libdir}/.*\\.so.*$

Name:           vdr-skindesigner
Epoch:          1
Version:        1.3.1
Release:        2%{?dist}
Summary:        VDR skin engine for skins written in XML
License:        GPL-2.0-or-later
URL:            https://gitlab.com/kamel5/skindesigner
Source0:        %{url}/-/archive/%{version}/%{sname}-%{version}.tar.bz2
# Plugin parameters passed by runvdr. Fedora specific, not in upstream.
Source1:        %{name}.conf
# For upstream: replace the FSF's stale postal address in COPYING with the
# license URLs; rpmlint rejects the old address.
Patch0:         %{name}-fsf-address.patch
# For upstream: default the channel logo path to VDR's shared <resdir>/logos
# instead of a plugin private directory the plugin never installs.
Patch1:         %{name}-logopath.patch
# For upstream: with parallel make the plugin compiled in an empty
# libskindesignerapi version and could link before the library existed.
Patch2:         %{name}-parallel-build.patch
# For upstream: libskindesignerapi dropped the distribution LDFLAGS.
Patch3:         %{name}-api-ldflags.patch

BuildRequires:  gcc-c++
BuildRequires:  make
BuildRequires:  gettext
BuildRequires:  pkgconfig(cairo)
BuildRequires:  pkgconfig(fontconfig)
BuildRequires:  pkgconfig(freetype2)
BuildRequires:  pkgconfig(libcurl)
BuildRequires:  pkgconfig(libjpeg)
BuildRequires:  pkgconfig(librsvg-2.0)
BuildRequires:  pkgconfig(libxml-2.0)
BuildRequires:  vdr-devel
Requires:       vdr(abi)%{?_isa} = %{vdr_apiversion}
# libskindesignerapi makes no ABI promise beyond this source tree, so the
# plugin needs the library from its own build.
Requires:       libskindesignerapi%{?_isa} = %{epoch}:%{version}-%{release}
# The bundled skins; without them only skins from the installer are usable.
Recommends:     %{name}-data = %{epoch}:%{version}-%{release}
# Channel logos are optional artwork read from <resdir>/logos at runtime.
Recommends:     vdr-channellogos
# Timer conflict info is pulled through VDR's service API behind a
# GetPlugin("epgsearch") null check, exactly like the epg2vdr and
# remotetimers integrations that were never hard requirements either.
Recommends:     vdr-epgsearch
# The skin installer in the setup menu clones and updates skins with git.
Recommends:     git-core

%description
Skindesigner is a skin engine for the Video Disk Recorder (VDR). Skins are
written in Skindesigner's XML description language instead of C++, and any
number of them can be installed side by side. Further skins can be
installed from the Skindesigner skin repository through the setup menu.

%package data
Summary:        Bundled skins and themes for %{name}
BuildArch:      noarch
Requires:       %{name} = %{epoch}:%{version}-%{release}

%description data
The MetrixHD and Estuary4VDR skins for %{name}, with their VDR themes.

%package -n libskindesignerapi
Summary:        Library that lets VDR plugins draw their OSD through Skindesigner

%description -n libskindesignerapi
Library which provides the Skindesigner API to other VDR plugins.
VDR plugins using this API are able to use all Skindesigner
facilities to display their OSD representation.

%package -n libskindesignerapi-devel
Summary:        Development files for libskindesignerapi
Requires:       libskindesignerapi%{?_isa} = %{epoch}:%{version}-%{release}
# The public headers include VDR's own.
Requires:       vdr-devel

%description -n libskindesignerapi-devel
Development files for libskindesignerapi.

%prep
%autosetup -p1 -n %{sname}-%{version}

# libskindesignerapi installs below /usr/local by default. Its paths can't
# be set on the make command line: that would override the plugin's LIBDIR.
sed -i \
    -e 's|^PREFIX ?= .*|PREFIX ?= %{_prefix}|' \
    -e 's|^LIBDIR ?= .*|LIBDIR ?= %{_libdir}|' \
    -e 's|^PCDIR  ?= .*|PCDIR  ?= %{_libdir}/pkgconfig|' \
    libskindesignerapi/Makefile

%build
%make_build

%install
# Upstream's install target derives every path from vdr.pc and puts each
# part where the plugin looks for it: themes in <configdir>/themes, the only
# place stock VDR reads them from; skins and their DTDs below
# <resdir>/plugins; the scripts in the compiled-in <libdir>/skindesigner.
%make_install

# The library install only creates the unversioned link.
ldconfig -n %{buildroot}%{_libdir}

# The skin installer clones into <configdir>/plugins/skindesigner/installerskins
# as the vdr user. Those skins reference their DTDs as ../../../dtd, which
# resolves to the dtd link next to that directory.
install -dm 755 %{buildroot}%{vdr_configdir}/plugins/%{sname}/installerskins
ln -s %{vdr_resdir}/plugins/%{sname}/dtd \
    %{buildroot}%{vdr_configdir}/plugins/%{sname}/dtd

install -Dpm 644 %{SOURCE1} \
    %{buildroot}%{_sysconfdir}/sysconfig/vdr-plugins.d/%{sname}.conf

%find_lang %{name}

%check
# vdr resolves VDRPluginCreator after dlopen; a plugin without that export
# is broken even if it links cleanly
nm -D --defined-only %{buildroot}%{vdr_libdir}/libvdr-%{sname}.so.%{vdr_apiversion} | grep -q ' VDRPluginCreator$'
# The compiled-in default logo path must be the shared one vdr-channellogos
# fills, and the compiled-in script path the one the scripts are installed to.
strings %{buildroot}%{vdr_libdir}/libvdr-%{sname}.so.%{vdr_apiversion} > strings.txt
grep -qx '%{vdr_resdir}/logos' strings.txt
grep -qx '%{vdr_libdir}/%{sname}/scripts' strings.txt
test -x %{buildroot}%{vdr_libdir}/%{sname}/scripts/vdrstats.default

%files -f %{name}.lang
%doc HISTORY README
%license COPYING
%config(noreplace) %{_sysconfdir}/sysconfig/vdr-plugins.d/%{sname}.conf
%{vdr_libdir}/libvdr-%{sname}.so.%{vdr_apiversion}
%{vdr_libdir}/%{sname}/
%dir %{vdr_resdir}/plugins/%{sname}/
%{vdr_resdir}/plugins/%{sname}/dtd/
%dir %{vdr_configdir}/plugins/%{sname}/
%{vdr_configdir}/plugins/%{sname}/dtd
%dir %attr(-,%{vdr_user},root) %{vdr_configdir}/plugins/%{sname}/installerskins/

%files data
%{vdr_resdir}/plugins/%{sname}/skins/
%config(noreplace) %{vdr_configdir}/themes/*.theme

%files -n libskindesignerapi
%doc libskindesignerapi/README
%license libskindesignerapi/COPYING
%{_libdir}/libskindesignerapi.so.0{,.*}

%files -n libskindesignerapi-devel
%{_includedir}/libskindesignerapi/
%{_libdir}/libskindesignerapi.so
%{_libdir}/pkgconfig/libskindesignerapi.pc

%changelog
* Thu Dec 03 2026 Martin Gansser <martinkg@fedoraproject.org> - 1:1.3.1-2
- Rebuilt for new VDR 2.8.4 API version 14

* Sun Sep 27 2026 Dirk Nehring <dnehring@gmx.net> - 1:1.3.1-1
- Update to 1.3.1
- Install the themes into /etc/vdr/themes, where stock VDR looks for them;
  they went to /var/lib/vdr/data/themes, which VDR never reads
- Install the widget scripts into /usr/lib64/vdr/skindesigner/scripts, the
  path compiled into the plugin, instead of below /usr/share
- Own a vdr writable /etc/vdr/plugins/skindesigner/installerskins, where the
  skin installer actually clones to, instead of an unused directory below
  /usr/share; recommend git-core, which the installer runs
- Document the /usr/share/vdr/logos default in README and skindesigner.conf
- Fix a parallel build race that compiled in an empty libskindesignerapi
  version (for upstream)
- Link libskindesignerapi with the distribution LDFLAGS (for upstream)
- Require the matching libskindesignerapi, recommend the -data subpackage
- Modernize spec: use upstream's install target, drop Group, the explicit
  ldconfig scriptlets and %%{set_build_flags}, rewrite the descriptions

* Thu Aug 20 2026 Dirk Nehring <dnehring@gmx.net> - 1:1.3.0-4
- Default the compiled-in logo path to the shared, skin-independent
  /usr/share/vdr/logos instead of a plugin private directory that is never
  installed; -l/--logopath is no longer needed in the sysconfig snippet
- Recommend vdr-channellogos, which installs artwork into that directory
- Demote vdr-epgsearch to a weak dependency: it is reached through VDR's
  service API behind a GetPlugin() null check, like epg2vdr and
  remotetimers, which were never hard requirements
- Drop the hard requirement on vdr-softhddevice; the only mention of it in
  the source is a comment, and it forced one particular output device on
  every install
- Add fsf-address patch for COPYING (for upstream)
- Modernize spec: drop the per-Fedora vdr_version table and the commented
  out git snapshot scaffolding, filter the private .so provides, use
  pkgconfig() build dependencies, add %%check for the plugin entry point
  and the default logo path
- Fix the sysconfig snippet, which described the tvguide plugin

* Sun Aug 02 2026 RPM Fusion Release Engineering <leigh123linux@rpmfusion.org> - 1:1.3.0-3
- Rebuilt for https://fedoraproject.org/wiki/Fedora_45_Mass_Rebuild

* Wed Jun 03 2026 Martin Gansser <martinkg@fedoraproject.org> - 1:1.3.0-2
- Rebuilt for new VDR 2.8.2 API version 13

* Mon Mar 30 2026 Martin Gansser <martinkg@fedoraproject.org> - 1:1.3.0-1
- Update to 1:1.3.0

* Mon Mar 23 2026 Martin Gansser <martinkg@fedoraproject.org> - 1:1.2.26-5
- Rebuilt for new VDR 2.8.1 API version 12

* Mon Feb 09 2026 Martin Gansser <martinkg@fedoraproject.org> - 1:1.2.26-4
- Rebuilt for new VDR API version 2.7.9

* Tue Feb 03 2026 Martin Gansser <martinkg@fedoraproject.org> - 1:1.2.26-3
- Rebuilt for new VDR API version 2.7.8

* Mon Feb 02 2026 RPM Fusion Release Engineering <sergiomb@rpmfusion.org> - 1:1.2.26-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_44_Mass_Rebuild

* Sun Oct 12 2025 Martin Gansser <martinkg@fedoraproject.org> - 1:1.2.26-1
- Update to 1:1.2.26

* Fri Aug 01 2025 Martin Gansser <martinkg@fedoraproject.org> - 1:1.2.25-7
- Rebuilt for new VDR API version 2.7.7

* Sun Jul 27 2025 RPM Fusion Release Engineering <sergiomb@rpmfusion.org> - 1:1.2.25-6
- Rebuilt for https://fedoraproject.org/wiki/Fedora_43_Mass_Rebuild

* Sat Jun 21 2025 Martin Gansser <martinkg@fedoraproject.org> - 1:1.2.25-5
- Rebuilt for new VDR API version 2.7.6

* Tue May 27 2025 Martin Gansser <martinkg@fedoraproject.org> - 1:1.2.25-4
- Rebuilt for new VDR API version 2.7.5

* Sun Mar 16 2025 Martin Gansser <martinkg@fedoraproject.org> - 1:1.2.25-3
- Rebuilt for new VDR API version 2.7.4

* Wed Jan 29 2025 RPM Fusion Release Engineering <sergiomb@rpmfusion.org> - 1:1.2.25-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_42_Mass_Rebuild

* Mon Nov 11 2024 Martin Gansser <martinkg@fedoraproject.org> - 1:1.2.25-1
- Update to 1:1.2.25

* Sun Nov 10 2024 Martin Gansser <martinkg@fedoraproject.org> - 1:1.2.24-1
- Update to 1:1.2.24

* Mon Oct 21 2024 Martin Gansser <martinkg@fedoraproject.org> - 1:1.2.23-2
- Rebuilt for new VDR API version 2.7.3

* Tue Oct 01 2024 Martin Gansser <martinkg@fedoraproject.org> - 1:1.2.23-1
- Update to 1:1.2.23
- Add epoch to allow upgrade to older release

* Fri Jul 26 2024 Martin Gansser <martinkg@fedoraproject.org> - 2.12-0.5.20240104git71b3e51
- Rebuilt for new VDR API version 2.6.9

* Sun Apr 21 2024 Martin Gansser <martinkg@fedoraproject.org> - 2.12-0.4.20240104git71b3e51
- Rebuilt for new VDR API version

* Sun Feb 04 2024 RPM Fusion Release Engineering <sergiomb@rpmfusion.org> - 2.12-0.3.20240104git71b3e51
- Rebuilt for https://fedoraproject.org/wiki/Fedora_40_Mass_Rebuild

* Fri Jan 26 2024 Martin Gansser <martinkg@fedoraproject.org> - 2.12-0.2.20240104git71b3e51
- Rebuilt for new VDR API version

* Tue Jan 09 2024 Martin Gansser <martinkg@fedoraproject.org> - 2.12-0.1.20240104git71b3e51
- Rebuilt for new VDR API version
- Update to 2.12

* Sat Oct 14 2023 Martin Gansser <martinkg@fedoraproject.org> - 1.2.22-1
- Update to 1.2.22

* Wed Sep 06 2023 Martin Gansser <martinkg@fedoraproject.org> - 1.2.21-1
- Update to 1.2.21

* Sat Aug 19 2023 Martin Gansser <martinkg@fedoraproject.org> - 1.2.20-1
- Update to 1.2.20

* Wed Aug 02 2023 RPM Fusion Release Engineering <sergiomb@rpmfusion.org> - 1.2.19-4
- Rebuilt for https://fedoraproject.org/wiki/Fedora_39_Mass_Rebuild

* Sun Dec 18 2022 Martin Gansser <martinkg@fedoraproject.org> - 1.2.19-3
- Rebuilt for new VDR API version

* Sat Dec 03 2022 Martin Gansser <martinkg@fedoraproject.org> - 1.2.19-2
- Rebuilt for new VDR API version

* Thu Nov 10 2022 Martin Gansser <martinkg@fedoraproject.org> - 1.2.19-1
- Update to 1.2.19
- Add missing algorithm include for std::min_element

* Mon Aug 08 2022 RPM Fusion Release Engineering <sergiomb@rpmfusion.org> - 1.2.18-4
- Rebuilt for https://fedoraproject.org/wiki/Fedora_37_Mass_Rebuild and ffmpeg
  5.1

* Thu Aug 04 2022 Martin Gansser <martinkg@fedoraproject.org> - 1.2.18-3
- Update to new github address

* Mon Apr 11 2022 Sérgio Basto <sergio@serjux.com> - 1.2.18-2
- Rebuilt for VDR 2.6.1

* Fri Feb 11 2022 Martin Gansser <martinkg@fedoraproject.org> - 1.2.18-1
- Update to 1.2.18

* Wed Feb 09 2022 RPM Fusion Release Engineering <sergiomb@rpmfusion.org> - 1.2.17-5
- Rebuilt for https://fedoraproject.org/wiki/Fedora_36_Mass_Rebuild

* Fri Feb 04 2022 Martin Gansser <martinkg@fedoraproject.org> - 1.2.17-4
- Rebuilt for new VDR API version

* Thu Dec 30 2021 Martin Gansser <martinkg@fedoraproject.org> - 1.2.17-3
- Rebuilt for new VDR API version

* Tue Aug 03 2021 RPM Fusion Release Engineering <leigh123linux@gmail.com> - 1.2.17-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_35_Mass_Rebuild

* Mon May 31 2021 Martin Gansser <martinkg@fedoraproject.org> - 1.2.17-1
- Update to 1.2.17

* Fri May 21 2021 Martin Gansser <martinkg@fedoraproject.org> - 1.2.16-1
- Update to 1.2.16

* Mon Apr 26 2021 Martin Gansser <martinkg@fedoraproject.org> - 1.2.15-2
- Rebuilt for new VDR API version

* Mon Mar 15 2021 Martin Gansser <martinkg@fedoraproject.org> - 1.2.15-1
- Update to 1.2.15

* Fri Mar 05 2021 Martin Gansser <martinkg@fedoraproject.org> - 1.2.14-1
- Update to 1.2.14

* Mon Feb 15 2021 Martin Gansser <martinkg@fedoraproject.org> - 1.2.13-1
- Update to 1.2.13

* Sun Feb 07 2021 Martin Gansser <martinkg@fedoraproject.org> - 1.2.12-1
- Update to 1.2.12

* Wed Feb 03 2021 Martin Gansser <martinkg@fedoraproject.org> - 1.2.11-1
- Update to 1.2.11

* Mon Jan 25 2021 Martin Gansser <martinkg@fedoraproject.org> - 1.2.10-1
- Update to 1.2.10

* Thu Jan 21 2021 Martin Gansser <martinkg@fedoraproject.org> - 1.2.9-1
- Update to 1.2.9

* Mon Jan 04 2021 Martin Gansser <martinkg@fedoraproject.org> - 1.2.8.6-3
- Rebuilt for new VDR API version

* Tue Dec 29 2020 Martin Gansser <martinkg@fedoraproject.org> - 1.2.8.6-2
- Move dtd and script files into base package
- Create softlink dtd files are expected in /etc/vdr/plugins/skindesigner
- Move themes into data package
- Move the two "builtin" skins into vdr-skindesigner-data
- fixes (rfbz#5881)

* Thu Dec 17 2020 Martin Gansser <martinkg@fedoraproject.org> - 1.2.8.6-1
- Update to 1.2.8.6

* Wed Oct 21 2020 Martin Gansser <martinkg@fedoraproject.org> - 1.2.8.5-2
- Rebuilt for new VDR API version

* Thu Sep 24 2020 Martin Gansser <martinkg@fedoraproject.org> - 1.2.8.5-1
- Update to 1.2.8.5

* Thu Aug 27 2020 Martin Gansser <martinkg@fedoraproject.org> - 1.2.8.4-3
- Rebuilt for new VDR API version

* Tue Aug 18 2020 RPM Fusion Release Engineering <leigh123linux@gmail.com> - 1.2.8.4-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_33_Mass_Rebuild

* Tue Jul 28 2020 Martin Gansser <martinkg@fedoraproject.org> - 1.2.8.4-1
- Update to 1.2.8.4

* Mon Feb 10 2020 Martin Gansser <martinkg@fedoraproject.org> - 1.2.8.2-1
- Update to 1.2.8.2

* Wed Feb 05 2020 RPM Fusion Release Engineering <leigh123linux@gmail.com> - 1.2.8.1-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_32_Mass_Rebuild

* Mon Oct 14 2019 Martin Gansser <martinkg@fedoraproject.org> - 1.2.8.1-1
- Update to 1.2.8.1

* Fri Aug 09 2019 RPM Fusion Release Engineering <leigh123linux@gmail.com> - 1.2.8-4
- Rebuilt for https://fedoraproject.org/wiki/Fedora_31_Mass_Rebuild

* Mon Jul 01 2019 Martin Gansser <martinkg@fedoraproject.org> - 1.2.8-3
- Rebuilt for new VDR API version 2.4.1

* Sun Jun 30 2019 Martin Gansser <martinkg@fedoraproject.org> - 1.2.8-2
- Rebuilt for new VDR API version

* Sat Jun 22 2019 Martin Gansser <martinkg@fedoraproject.org> - 1.2.8-1
- Update to 1.2.8
- Dropped skindesigner.diff.gz

* Tue Jun 18 2019 Martin Gansser <martinkg@fedoraproject.org> - 1.2.7-9
- Rebuilt for new VDR API version
- Add skindesigner.diff.gz to fix invalid lock sequence report

* Tue Mar 05 2019 RPM Fusion Release Engineering <leigh123linux@gmail.com> - 1.2.7-8
- Rebuilt for https://fedoraproject.org/wiki/Fedora_30_Mass_Rebuild

* Tue Nov 13 2018 Martin Gansser <martinkg@fedoraproject.org> - 1.2.7-7
- Create path where XML skins are installed by the Skindesigner Installer

* Tue Oct 30 2018 Martin Gansser <martinkg@fedoraproject.org> - 1.2.7-6
- Add dtd setup files

* Thu Oct 11 2018 Martin Gansser <martinkg@fedoraproject.org> - 1.2.7-5
- Add BR gcc-c++

* Sun Aug 19 2018 Leigh Scott <leigh123linux@googlemail.com> - 1.2.7-4
- Rebuilt for Fedora 29 Mass Rebuild binutils issue

* Fri Jul 27 2018 RPM Fusion Release Engineering <leigh123linux@gmail.com> - 1.2.7-3
- Rebuilt for https://fedoraproject.org/wiki/Fedora_29_Mass_Rebuild

* Tue Apr 17 2018 Martin Gansser <martinkg@fedoraproject.org> - 1.2.7-2
- Rebuilt for vdr-2.4.0

* Mon Mar 05 2018 Martin Gansser <martinkg@fedoraproject.org> - 1.2.7-1
- Update to 1.2.7

* Fri Feb 23 2018 Martin Gansser <martinkg@fedoraproject.org> - 1.2.6-1
- Update to 1.2.6

* Thu Aug 31 2017 RPM Fusion Release Engineering <kwizart@rpmfusion.org> - 1.2.3-3
- Rebuilt for https://fedoraproject.org/wiki/Fedora_27_Mass_Rebuild

* Mon Mar 20 2017 RPM Fusion Release Engineering <kwizart@rpmfusion.org> - 1.2.3-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_26_Mass_Rebuild

* Mon Oct 03 2016 Martin Gansser <martinkg@fedoraproject.org> - 1.2.3-1
- Update to 1.2.3

* Sat Sep 24 2016 Martin Gansser <martinkg@fedoraproject.org> - 1.2.2-1
- Update to 1.2.2

* Sun Jul 31 2016 Martin Gansser <martinkg@fedoraproject.org> - 1.2.1-1
- Update to 1.2.1

* Sat Jun 25 2016 Martin Gansser <martinkg@fedoraproject.org> - 1.1.5-1
- Update to 1.1.5

* Fri Jun 24 2016 Martin Gansser <martinkg@fedoraproject.org> - 1.1.4-1
- Update to 1.1.4

* Mon Jun 13 2016 Martin Gansser <martinkg@fedoraproject.org> - 1.1.3-1
- Update to 1.1.3

* Mon May 30 2016 Martin Gansser <martinkg@fedoraproject.org> - 1.1.2-1
- Update to 1.1.2

* Fri May 27 2016 Martin Gansser <martinkg@fedoraproject.org> - 1.1.0-1
- Update to 1.1.0

* Sat May 14 2016 Martin Gansser <martinkg@fedoraproject.org> - 1.0.3-1
- Update to 1.0.3

* Mon May 02 2016 Martin Gansser <martinkg@fedoraproject.org> - 1.0.2-1
- Update to 1.0.2

* Sun Apr 17 2016 Martin Gansser <martinkg@fedoraproject.org> - 1.0.0-1
- Update to 1.0.0

* Thu Mar 31 2016 Martin Gansser <martinkg@fedoraproject.org> - 0.9.5-1
- Update to 0.9.5

* Tue Mar 29 2016 Martin Gansser <martinkg@fedoraproject.org> - 0.9.4-1
- Update to 0.9.4

* Wed Mar 23 2016 Martin Gansser <martinkg@fedoraproject.org> - 0.9.3-1
- Update to 0.9.3

* Sun Mar 20 2016 Martin Gansser <martinkg@fedoraproject.org> - 0.9.1-1
- Update to 0.9.1

* Mon Mar 14 2016 Martin Gansser <martinkg@fedoraproject.org> - 0.9.0-1
- Update to 0.9.0

* Tue Mar 08 2016 Martin Gansser <martinkg@fedoraproject.org> - 0.8.8-1
- Update to 0.8.8

* Sun Feb 28 2016 Martin Gansser <martinkg@fedoraproject.org> - 0.8.7-1
- Update to 0.8.7

* Sun Feb 21 2016 Martin Gansser <martinkg@fedoraproject.org> - 0.8.6-1
- Update to 0.8.6

* Sun Feb 14 2016 Martin Gansser <martinkg@fedoraproject.org> - 0.8.5-1
- Update to 0.8.5

* Sat Feb 13 2016 Martin Gansser <martinkg@fedoraproject.org> - 0.8.4-1
- Update to 0.8.4
- Corrected spelling-error

* Wed Feb 10 2016 Martin Gansser <martinkg@fedoraproject.org> - 0.8.3-1
- Update to 0.8.3

* Sat Feb 06 2016 Martin Gansser <martinkg@fedoraproject.org> - 0.8.2-1
- Update to 0.8.2

* Mon Feb 01 2016 Martin Gansser <martinkg@fedoraproject.org> - 0.8.1-1
- Update to 0.8.1
- Cleanup

* Sun Jan 31 2016 Martin Gansser <martinkg@fedoraproject.org> - 0.8.0-1
- Update to 0.8.0
- Added vdr-skindesigner-0.8.0-makefile.patch
- Added vdr-skindesigner-0.8.0-svdrp.patch

* Fri Aug 14 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.7.2-1
- Update to 0.7.2

* Fri Aug 14 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.7.1-1
- Update to 0.7.1

* Sun Aug 09 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.7.0-1
- Update to 0.7.0
- added Patch that fixed compiling for unpatched VDR

* Thu Jul 30 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.6.3-1
- Update to 0.6.3

* Sat Jul 18 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.6.2-1
- Update to 0.6.2

* Fri Jul 10 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.6.1-1
- Update to 0.6.1

* Mon Jun 15 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.5.3-1
- Update to 0.5.3

* Thu Jun 04 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.5.2-1
- Update to 0.5.2

* Mon Jun 01 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.5.1-1
- Update to 0.5.1

* Sat May 30 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.5.0-1
- Update to 0.5.0

* Fri May 22 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.4.8-1
- Update to 0.4.8

* Sat May 16 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.4.7-1
- Update to 0.4.7

* Thu May 14 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.4.6-1
- Update to 0.4.6

* Sun May 10 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.4.5-1
- Update to 0.4.5

* Fri May 01 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.4.4-1
- Update to 0.4.4

* Sun Apr 12 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.4.3-1
- Update to 0.4.3

* Wed Apr 08 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.4.2-2
- corrected /sbin/ldconfig calls in %%post and %%postun
- corrected unversioned libskindesignerapi.so.* name
- dropped Requires: pkgconfig from libskindesignerapi-devel
- dropped unversioned-explicit-provides libskindesignerapi.so.0
- corrected description for libskindesignerapi-devel package
- added Requires: libskindesignerapi%%{?_isa} = %%{version}-%%{release}

* Tue Apr 07 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.4.2-1
- Update to 0.4.2
- added libskindesignerapi subpackage

* Sat Mar 28 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.3.3-1
- Update to 0.3.3

* Fri Mar 20 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.3.2-1
- Update to 0.3.2

* Fri Mar 20 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.3.1-1
- Update to 0.3.1

* Fri Mar 13 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.3.0-1
- mark license files as %%license where available
- Update to 0.3.0

* Sat Jan 31 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.2.2-1
- Update to 0.2.2

* Tue Jan 27 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.2.1-1
- Update to 0.2.1

* Sun Jan 25 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.2.0-1
- Update to 0.2.0

* Thu Jan 22 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.1.6-1
- Update to 0.1.6

* Tue Jan 20 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.1.5-1
- Update to 0.1.5

* Sun Jan 18 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.1.4-1
- Update to 0.1.4

* Thu Jan 15 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.1.3-1
- Update to 0.1.3

* Tue Jan 06 2015 Martin Gansser <martinkg@fedoraproject.org> - 0.1.2-1
- Update to 0.1.2

* Sat Dec 20 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.1.1-2
- rebuild

* Fri Dec 19 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.1.1-1
- Update to 0.1.1

* Sat Dec 06 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.1.0-1
- Update to 0.1.0

* Sun Nov 30 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.8-1
- Update to 0.0.8

* Mon Nov 24 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.6-2
- Rebuild
- removed BR GraphicsMagick-c++-devel

* Sat Nov 22 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.6-1
- Update to 0.0.6

* Sat Nov 15 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.5-4
- added BR libjpeg-turbo-devel

* Sat Nov 15 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.5-3
- added BR librsvg2-devel

* Sat Nov 15 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.5-2
- added BR cairo-devel

* Sat Nov 15 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.5-1
- Update to 0.0.5

* Sun Oct 26 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.3-1
- Update to 0.0.3

* Sat Oct 25 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.1-12.20141025gitee39eb8
- rebuild for new git release

* Sat Oct 25 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.1-11.20141023git69af1d5
- rebuild for new git release

* Mon Oct 20 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.1-10.20141020git1809656
- rebuild for new git release

* Sun Oct 19 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.1-9.20141019git49c6ef5
- rebuild for new git release

* Sun Oct 19 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.1-8.20141019git4d0e2e7
- rebuild for new git release

* Sat Oct 18 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.1-7.20141018git762115b
- rebuild for new git release

* Wed Oct 15 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.1-6.20141015git6b16f46
- rebuild for new git release

* Sat Oct 11 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.1-5.20141011git71aed6f
- rebuild for new git release

* Tue Oct 07 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.1-4.20141007giteebe8ac
- rebuild for new git release

* Sun Oct 05 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.1-3.20141004gite14982a
- make install preserve timestamps
- added main directory in section %%files data in order to own all its sub-directories and files.

* Sat Oct 04 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.1-2.20141004gite14982a
- rebuild for new git release

* Sat Oct 04 2014 Martin Gansser <martinkg@fedoraproject.org> - 0.0.1-1.20141004gite688ad96
- Initial build
