# Tags the build with the Slurm release it was compiled against, e.g. ".sl2411".
# Expands to nothing when Slurm was not installed from an RPM.
%global slurm_version %(rpm -q --qf '%%{VERSION}' slurm-devel 2>/dev/null | awk -F. '/^[0-9]/{print ".sl"$1$2}')
%define _use_internal_dependency_generator 0
%define __find_requires %{_builddir}/find-requires

Name:           vmocs-slurm-plugin
Version:        %{VMOCS_VER}
Release:        1%{slurm_version}%{?dist}
Summary:        SPANK plugin that boots vmocs virtual machines as Slurm jobs
License:        GPL-3.0-or-later
URL:            https://github.com/naveenrajm7/vmocs
Source:         %{name}-%{version}.tar.xz

BuildRequires:  make gcc slurm-devel

%global debug_package %{nil}

%description
A SPANK plugin for the Slurm Workload Manager that lets users boot a virtual
machine as their job with "srun --vm-image TEMPLATE". The plugin maps the
Slurm CPU, memory and GPU allocation onto the guest, keeps the job alive for
the VM's lifetime, and tears the VM down when the job ends.

The vmocs command line tool must be installed separately on every compute
node; it is not shipped as an RPM.

%prep
%setup -q
# Dummy binary used only to derive an RPM dependency on libslurm.so, pinning
# the package to the Slurm release its SPANK ABI was built against.
echo 'int main(){}' > %{_builddir}/libslurm_dummy.c
cat <<EOF > %{_builddir}/find-requires
#!/bin/sh
{ echo %{_builddir}/libslurm_dummy; cat; } | \
    %{_rpmconfigdir}/find-requires
EOF
chmod +x %{_builddir}/find-requires

%build
%make_build prefix=%{_prefix} VMOCS_VER=%{version}
# --no-as-needed is required: the dummy references no libslurm symbols, so
# toolchains that default to --as-needed would drop the DT_NEEDED entry.
%{__cc} -Wl,--no-as-needed -o %{_builddir}/libslurm_dummy %{_builddir}/libslurm_dummy.c -lslurm

%install
%make_install prefix=%{_prefix} libdir=%{_libdir} datarootdir=%{_datadir} DESTDIR=%{buildroot} VMOCS_VER=%{version}

%files
%license LICENSE
%doc README.md
%{_libdir}/slurm/spank_vmocs.so
%dir %{_datadir}/vmocs
%{_datadir}/vmocs/vmocs.conf

%changelog
* Wed Dec 02 2026 Naveenraj Muthuraj <22456988+naveenrajm7@users.noreply.github.com> - 0.2.1-1
- Allocate the VNC console port per launch with {alloc} or an unset vnc-port
- Pre-flight a fixed vnc-port and name the conflict before QEMU starts
- Add vnc-bind to keep the guest console on loopback
- Resolve every host port before creating runtime state, leaving no orphans

* Tue Dec 01 2026 Naveenraj Muthuraj <22456988+naveenrajm7@users.noreply.github.com> - 0.2.0-1
- Allocate host port forwards per launch with {alloc} and pre-flight fixed ones
- Package the bundled Vagrant keypair needed by insert-key rotation
- Fail fast on an unusable ssh-key instead of waiting out ssh-timeout
- Create the shared runtime directory sticky so every user on a node can launch
- Expose guest vCPUs as cores so Windows client editions see more than two

* Fri Oct 30 2026 Naveenraj Muthuraj <22456988+naveenrajm7@users.noreply.github.com> - 0.1.6-1
- Forward selected environment variables to Windows guests off the command line
- Stage Windows values in a user-only directory and refuse later checkpoints
- Rotate the bootstrap SSH key and prove it is rejected before staging secrets

* Sun Oct 25 2026 Naveenraj Muthuraj <22456988+naveenrajm7@users.noreply.github.com> - 0.1.5-1
- Preserve user ownership for checkpoints saved by root cleanup
- Complete saves after clean TPM shutdown and tolerate teardown races
- Scope -no-shutdown to supervised sessions and surface QEMU startup logs
- Honor VMOCS_CONFIG for manual commands on compute nodes

* Tue Oct 20 2026 Naveenraj Muthuraj <22456988+naveenrajm7@users.noreply.github.com> - 0.1.4-1
- Add configurable SSH command syntax and Windows OpenSSH argument quoting

* Thu Oct 08 2026 Naveenraj Muthuraj <22456988+naveenrajm7@users.noreply.github.com> - 0.1.3-1
- Preserve repeated --vm-forward-env names across every SPANK context

* Thu Oct 08 2026 Naveenraj Muthuraj <22456988+naveenrajm7@users.noreply.github.com> - 0.1.2-1
- Forward selected environment variables to the guest with --vm-forward-env

* Wed Oct 07 2026 Naveenraj Muthuraj <22456988+naveenrajm7@users.noreply.github.com> - 0.1.1-1
- Add optional host user identity provisioning for cloud-init guests
- Expand and resolve home-relative mount paths before sharing them

* Fri Sep 25 2026 Naveenraj Muthuraj <22456988+naveenrajm7@users.noreply.github.com> - 0.1.0-1
- Add supervised sessions, sidecars, checkpoints, and network policies
- Publish RPM as an automated GitHub release asset

* Fri Aug 07 2026 Naveenraj Muthuraj <22456988+naveenrajm7@users.noreply.github.com> - 0.0.4-1
- Initial package
