.. _vmocs-templates.yaml(5):

templates.yaml
==============

Synopsis
--------

``/etc/vmocs/templates.yaml``, ``~/.vmocs/templates.yaml``

Description
-----------

Defines named VM templates.  Each template is a YAML mapping of settings.
Templates can inherit from another template via the ``inherits:`` field;
child settings override parent settings.

Template Locations
------------------

vmocs loads templates from two sources, in order:

1. **System templates** (required) — the path is resolved as follows:

   a. ``VMOCS_TEMPLATES`` environment variable
   b. ``templates:`` key in ``vmocs.yaml``
   c. Same directory as ``vmocs.yaml`` (fallback)

2. **User templates** (optional) — ``~/.vmocs/templates.yaml``.
   Loaded silently if present; skipped without error if absent.
   When user templates are found, vmocs prints a notice to stderr::

      Note: merging 2 user template(s) from /home/user/.vmocs/templates.yaml

Template names must be unique across both files.  Defining the same name in
both system and user templates is an error.

Cluster deployments
~~~~~~~~~~~~~~~~~~~

For a shared cluster, set the system templates path in ``vmocs.yaml``::

   templates: /etc/vmocs/templates.yaml

All users on the cluster then share those templates automatically.  Individual
users can add personal templates in ``~/.vmocs/templates.yaml`` without
modifying the cluster file.

To override the path at runtime without editing ``vmocs.yaml``::

   VMOCS_TEMPLATES=/other/path/templates.yaml vmocs template list

Fields
------

.. describe:: inherits

   Name of a parent template.  All parent settings are copied into the child;
   any field defined in the child overrides the corresponding parent field.

.. describe:: description

   Human-readable description shown by ``vmocs template list``.

.. describe:: image

   Absolute path to the base ``qcow2`` disk image.  vmocs creates a temporary
   overlay on top of this image at launch time so the original is never
   modified.

.. describe:: image-dir

   Directory containing ``qcow2`` images.  vmocs uses the first ``*.qcow2``
   file found.  Define either ``image-dir`` or ``image``.  If both are set,
   ``image-dir`` currently takes precedence when a snapshot is not in use.

.. describe:: boot-mode

   How the guest is configured for SSH access:

   ``cloud-init`` *(default)*
     vmocs generates an ephemeral ED25519 key pair, writes a cloud-init
     ISO (``meta-data`` + ``user-data``), and attaches it as a CD-ROM drive.
     Requires a cloud-init-enabled guest image.

   ``vagrant``
     vmocs injects the standard Vagrant insecure public key and then
     rotates it to an ephemeral key after first SSH contact.  Works for
     Windows, BSD, or any image following the Vagrant convention.

.. describe:: ssh-user

   Username for the initial SSH connection.  Default: ``root``.

   Typical values: ``ubuntu`` (cloud-init images), ``vagrant`` (Vagrant boxes).

.. describe:: ssh-command-style

   Syntax used to construct attached guest commands. Use ``posix`` (the
   default) for Linux and other POSIX guests. Use ``windows`` for Windows
   OpenSSH guests so vmocs applies Windows argument quoting and does not emit
   the POSIX ``exec`` keyword. Both styles support ``vmocs run --forward-env``.
   Windows forwarding requires Windows PowerShell 5.1 (``powershell.exe``), an
   explicit executable such as ``powershell.exe`` or ``cmd.exe`` as the guest
   command, ``boot-mode: vagrant``, and ``insert-key: true`` for an ephemeral
   per-launch SSH key. vmocs captures and pins the first guest host key (trust
   on first use), rotates the bootstrap key, and confirms a full reboot before
   staging. Example::

      ssh-command-style: windows

.. describe:: host-user-identity

   When ``true``, ignore ``ssh-user`` and use NoCloud data to create the
   submitting host user in the guest with the same username, UID, and primary
   GID.  The generated account receives the per-launch SSH key and passwordless
   sudo access.  This requires ``boot-mode: cloud-init`` and
   ``insert-key: true``.  Default: ``false``.

   Matching numeric IDs lets an unprivileged QEMU process expose writable host
   directories without leaving files owned by a different user.

.. describe:: ssh-timeout

   Maximum seconds to wait for SSH to become available after QEMU starts.
   Default: ``120``.

.. describe:: qemu-bin

   Override the global ``qemu-bin`` path for this template.  Useful when
   different templates require different QEMU versions.

.. describe:: cpu-model

   QEMU CPU model passed to ``-cpu``.  Defaults to ``host``.  For the initial
   rocJitsu/rocm-ernic bring-up, ``EPYC`` matches the validated vfio-user
   command line.

.. describe:: machine-type

   QEMU machine type passed to ``-machine``.  Default: ``q35``.
   Examples: ``q35``, ``pc-q35-8.2``.

.. describe:: disk-model

   QEMU disk controller model.  Valid values: ``virtio`` *(default)*,
   ``virtio-scsi``, ``ide``, ``nvme``.

.. describe:: disk-cache

   QEMU disk cache mode.  Valid values: ``unsafe`` *(default)*,
   ``writeback``, ``none``, ``writethrough``, ``directsync``.

.. describe:: firmware

   Path to a UEFI firmware image (``OVMF_CODE``).  When set, vmocs passes
   ``-drive if=pflash`` for both the code and vars images, enabling UEFI boot.

.. describe:: firmware-vars-template

   Path to the UEFI variable store template (``OVMF_VARS``).  vmocs copies
   this file to the runtime directory at launch so each VM gets its own
   writable variable store.

.. describe:: snapshot

   Path to a snapshot directory created by ``vmocs snapshot create``.  When
   set, vmocs restores the VM from the saved memory and disk state instead of
   performing a full boot (~3–5 s vs. full boot time).

.. describe:: display

   Guest display backend.  Default: ``none`` (headless).  Set to ``vnc`` to
   enable a VNC server.

.. describe:: vnc-port

   VNC listening port.  Only used when ``display: vnc``.  QEMU derives the
   display number as ``vnc-port - 5900``.

   Write ``{alloc}``, or leave it unset, to have vmocs pick a free port from
   ``network.vnc-port-range`` for each launch.  A fixed port limits the
   template to one VM per node, because the second launch cannot bind it;
   that used to surface only as a QMP socket timeout, and is now reported as
   a port conflict before QEMU starts.

   The chosen port is printed by ``vmocs launch`` and ``vmocs list`` and
   recorded under ``vnc_console`` in the job's ``vm.json``::

      display: vnc
      vnc-port: "{alloc}"
      vnc-bind: 127.0.0.1

.. describe:: vnc-bind

   Address the VNC console listens on.  Default ``0.0.0.0``, which makes the
   guest desktop reachable from outside the node; vmocs logs a warning when
   that is in effect.  Set ``127.0.0.1`` to keep the console private and
   reach it over an SSH tunnel.

.. describe:: clock-offset

   Guest clock offset: ``utc`` (default) or ``localtime``.  Use
   ``localtime`` for Windows guests.

.. describe:: hyperv

   Boolean.  Enable Hyper-V enlightenments (``-cpu ...,hv_*``).  Improves
   performance for Windows guests.

.. describe:: smm

   Boolean.  Enable System Management Mode (required for Secure Boot with OVMF
   ``*.ms.fd`` firmware).

.. describe:: tpm

   Boolean.  Attach a software TPM 2.0 device (``swtpm``).  Required for
   Windows 11.

.. describe:: emulated-devices

   Ordered list of host-emulated PCI devices.  Each entry can be a type name
   or a mapping with a ``type`` field.  Supported types are ``rocm-ernic`` and
   ``rocjitsu``.  rocJitsu also accepts a profile name resolved through the
   operator-owned ``sidecars.rocjitsu.profiles`` mapping in ``vmocs.yaml``.

   vmocs starts one native sidecar per entry, waits for its Unix socket, and
   attaches it with QEMU's ``vfio-user-pci`` device.  These devices require a
   QEMU build that reports ``vfio-user-pci`` in ``-device help``, the ``q35``
   machine, and shared guest memory.  Snapshots and ``vmocs launch --detach``
   are intentionally rejected for these templates in the first implementation.

   Example::

      qemu-bin: /opt/qemu-vfio/bin/qemu-system-x86_64
      machine-type: q35
      cpu-model: EPYC
      emulated-devices:
        - type: rocm-ernic
        - type: rocjitsu
          profile: mi455x

.. describe:: insert-key

   Boolean.  Default: ``true``.  Whether to inject the SSH key via cloud-init
   or Vagrant mechanism.  Set to ``false`` when using a pre-provisioned static
   SSH key. Windows environment forwarding requires ``true`` and performs a
   verified key rotation plus full guest reboot before staging. The Vagrant
   bootstrap path assumes the compute host has no hostile local co-tenant;
   stronger deployments must inject the per-launch key before ``sshd`` listens
   or isolate the QEMU host forward.

.. describe:: ssh-key

   Absolute path to a pre-existing private key to use for SSH instead of
   generating an ephemeral key.  Only used when ``insert-key: false``.

.. describe:: pci-root-port

   Boolean.  Add a PCI root port device per PCI passthrough device.  Needed
   for AMD GPUs and any device sensitive to PCIe topology.

.. describe:: extra-hostfwd

   List of extra QEMU ``hostfwd`` entries appended to the user-mode network
   device.  Each entry uses the QEMU syntax
   ``protocol:hostaddr:hostport-:guestport``.  This legacy field is equivalent
   to ``network.hostfwd``.  Bind sensitive services to ``127.0.0.1``; an empty
   host address exposes the port on every host interface, and vmocs logs a
   warning when it finds one.  Default: ``[]``.

   Write the host port as ``{alloc}`` to have vmocs pick a free port per
   launch, as it already does for the management SSH forward.  A fixed host
   port allows only one VM per node, because the second launch cannot bind
   it.  See ``network.hostfwd`` below.

   Example::

      extra-hostfwd:
        - tcp:127.0.0.1:{alloc}-:3389
        - tcp:127.0.0.1:{alloc}-:5985

.. describe:: network

   Per-template QEMU network policy.  The mapping is merged over the
   global ``network`` defaults from ``vmocs.yaml``.  Supported fields are:

   ``mode``
     ``user`` selects QEMU's SLIRP backend.  ``passt`` selects QEMU's native
     passt backend, available since QEMU 10.1, and requires the ``passt``
     executable on the compute node.  vmocs creates the appropriate SSH
     forward for either backend.

   ``restrict``
     Boolean.  When true, QEMU prevents the guest from contacting the host or
     routing packets to outside networks.  Explicit ``hostfwd`` and
     ``guestfwd`` rules remain active.  This is the deny-by-default mode for an
     agent sandbox.

   ``ipv4``, ``ipv6``
     Booleans mapped to QEMU's user-network protocol switches.  Explicitly
     disable an unused protocol so it cannot become an alternate egress path.

   ``hostfwd``
     List of QEMU inbound forwarding rules.  vmocs independently adds a
     loopback-only SSH rule for guest management.  Bind additional rules to
     ``127.0.0.1`` unless remote access is intentional; an empty host address
     binds every interface and is reported as a warning at launch.

     The host port may be written as ``{alloc}``, in which case vmocs picks a
     free port from ``network.ssh-port-range`` for each launch.  Without it a
     fixed host port limits the template to one VM per node: the second
     launch gets its own SSH port but QEMU then refuses to start, which
     previously surfaced only as a QMP socket timeout.  vmocs now checks every
     fixed port before starting QEMU and names the conflicting one.

     Allocated ports are printed by ``vmocs launch`` and recorded under
     ``host_forwards`` in the job's ``vm.json``::

        network:
          hostfwd:
            - tcp:127.0.0.1:{alloc}-:3389

        $ vmocs launch windows-runner
        VM ready  job_id=12345  ssh -i ... -p 60222 vagrant@127.0.0.1
          forward  tcp 127.0.0.1:60223 -> guest :3389

   ``guestfwd``
     List of QEMU outbound TCP forwarding rules.  With ``restrict: true``,
     these rules can expose selected host/IP and port pairs at synthetic guest
     addresses.  They are explicit conduits, not a transparent firewall.
     Both QEMU's persistent ``tcp:`` chardev and per-connection ``cmd:`` forms
     are supported.  The latter can run a fixed connector such as
     ``/usr/bin/nc example.com 443`` and is appropriate only in
     administrator-controlled templates.

   ``options``
     List of additional QEMU ``-netdev`` options, without the backend and
     ``id=net0`` prefix.  For ``user``, this exposes features such as ``net=``,
     ``host=``, ``dns=``, ``dnssearch=``, and ``dhcpstart=``.  For ``passt``,
     it exposes QEMU's passt properties such as ``mtu=``, ``dns=``,
     ``outbound-if4=``, and protocol toggles.  Keys managed by dedicated vmocs
     fields cannot be overridden here.

   The following fields apply only to ``mode: passt``:

   ``bind``
     Address, or ``%interface``, shared by passt's inbound listeners.  Default
     is ``127.0.0.1``, keeping the management SSH port private.  Set
     ``0.0.0.0`` only when remote inbound access is intentional.

   ``tcp-ports``, ``udp-ports``
     Lists of passt port specifications, such as ``8080:80``.  vmocs prepends
     its dynamic host-port-to-guest-22 TCP mapping.  UDP defaults to ``none``
     so passt does not implicitly open a UDP listener matching that SSH port.
     All entries use the single address from ``bind``.

   Deny-by-default agent template::

      secure-agent:
        inherits: base-ubuntu
        network:
          restrict: true
          ipv6: false

   Restricted template with one HTTPS destination::

      api-agent:
        inherits: secure-agent
        network:
          restrict: true
          ipv6: false
          guestfwd:
            - tcp:10.0.2.100:443-cmd:/usr/bin/nc api.example.com 443

   The guest reaches that endpoint through ``10.0.2.100:443``.  For HTTPS,
   preserve the hostname used for TLS, for example with
   ``curl --resolve api.example.com:443:10.0.2.100``.  QEMU user networking
   cannot express transparent domain or CIDR allowlists; use a filtered TAP or
   bridge, or an egress proxy, when policy must cover arbitrary addresses,
   protocols, or changing DNS results.

   This constrains code running inside the guest; it is not a policy boundary
   against an untrusted template author.  Administrators must control template
   fields such as ``custom-args`` and PCI passthrough, either of which can add
   another network path.  Separately configured listeners such as VNC are not
   governed by this user-network policy either.

   Native passt backend example (QEMU 10.1 or newer)::

      passt-agent:
        inherits: base-ubuntu
        qemu-bin: /opt/qemu-vfio/bin/qemu-system-x86_64
        network:
          mode: passt
          ipv6: false
          tcp-ports:
            - 8080:80

   Passt runs outside the QEMU process and provides unprivileged outbound and
   explicit inbound connectivity.  It does not implement destination
   allowlisting; use the ``user`` backend's ``restrict`` and ``guestfwd``
   controls for deny-by-default templates.

.. describe:: pci-roms

   Mapping of ``vendor:device`` PCI ID pairs to ROM file paths.  When a PCI
   passthrough device matches a key in this mapping, vmocs passes
   ``romfile=<path>`` to the ``vfio-pci`` device.  Only applied to
   display-class (``0x03xx``) devices.  Default: ``{}``.

   Required for APU/iGPU passthrough where the GPU has no on-board vBIOS ROM
   and QEMU must supply one externally.

   Example::

      pci-roms:
        1002:1586: /var/lib/vmocs/roms/vbios_1002_1586.bin

.. describe:: gpu

   Reserved template field.  The current Slurm plugin does not consult it;
   GPU passthrough is driven by the VFIO group devices allowed to the job by
   Slurm GRES configuration.

.. describe:: bind-vcpus

   Reserved boolean field.  Explicit per-vCPU pinning is not currently
   implemented.  Under Slurm, the QEMU process still inherits the task's CPU
   cgroup constraints.

.. describe:: user-data

   Reserved field.  Custom cloud-init user-data is not currently applied;
   vmocs generates user-data containing the selected SSH user and ephemeral
   public key.

.. describe:: kernel

   Path to a Linux kernel image for direct kernel boot (bypasses BIOS/UEFI).
   When set, vmocs passes ``-kernel`` and a default ``-append`` with
   ``console=ttyS0 root=/dev/vda1`` unless ``custom-args`` contains
   ``-append``.

.. describe:: mount-points

   Map of host directories to share with the guest.  Each entry has a name
   (used as the mount tag inside the guest), a ``path``, and an optional
   ``type``.  A leading ``~`` in ``path`` expands to the submitting user's
   home directory.

   Supported types:

   ``virtio-9p`` *(default)*
     Built into QEMU, no extra daemon required.  Supports ``readonly: true``.

   ``virtio-fs``
     Uses ``virtiofsd`` as a sidecar daemon.  Higher performance but requires
     shared memory backing and does not support read-only mounts.

   Full syntax::

      mount-points:
        home:
          path: /home/user
          type: virtio-fs
        scratch:
          path: /tmp/scratch
          type: virtio-9p
          readonly: true

   Shorthand (defaults to ``virtio-9p``)::

      mount-points:
        home: /home/user

.. describe:: extra-disks

   List of additional persistent disks to attach to the VM.  Each entry is a
   mapping with the following keys:

   ``file`` *(required)*
     Absolute path to an existing ``qcow2`` or ``raw`` disk image.  The file
     must exist before launch.  vmocs attaches it directly — no COW overlay is
     created, so writes are persistent and the user owns the file's lifecycle.

   ``device`` *(optional)*
     QEMU disk controller model for this disk: ``virtio``, ``virtio-scsi``,
     ``ide``, or ``nvme``.  Defaults to the template's ``disk-model``.

     .. note::

        The ``nvme`` device requires full upstream QEMU
        (``qemu-system-x86_64``).  RHEL/CentOS ``qemu-kvm`` may not include
        it.  Check with ``qemu -device help | grep nvme``.

   ``cache`` *(optional)*
     Cache mode for this disk.  Same values as ``disk-cache``.  Defaults to
     the template's ``disk-cache``.

   ``serial`` *(optional)*
     Serial number string for the disk device.  Only meaningful for ``nvme``
     devices.  Defaults to ``VMOCS-NVME-<index>``.

   Extra disks appear as sequential block devices inside the guest (``vdb``,
   ``vdc``, … for virtio; ``/dev/nvme0n1``, ``/dev/nvme1n1`` for NVMe).  On
   teardown, extra disk files are left untouched.

   Extra disks are **not included in snapshots or VM saves** — only the
   primary OS disk (``drive0``) is managed by vmocs.

   Example::

      extra-disks:
        - file: /shared/data/scratch.qcow2
          device: nvme
          cache: none
          serial: SCRATCH-0
        - file: /home/user/data.qcow2
          device: virtio
          cache: writeback

.. describe:: custom-args

   List of raw QEMU arguments appended verbatim to the QEMU command line.
   Use for options that have no dedicated template field.

Examples
--------

Minimal cloud-init template::

   base-ubuntu:
     image: /tmp/ubuntu-24.04.qcow2
     machine-type: q35
     disk-model: virtio
     disk-cache: unsafe
     ssh-user: ubuntu
     ssh-timeout: 180

Inheritance and fast restore::

   snap-ubuntu:
     inherits: base-ubuntu
     snapshot: /tmp/ubuntu-snap

Extra persistent disk::

   rocm-nvme:
     inherits: base-ubuntu
     extra-disks:
       - file: /shared/data/scratch.qcow2
         device: nvme
         cache: none
         serial: SCRATCH-0

UEFI Windows guest with TPM::

   windows-vm:
     image: /tmp/win11.qcow2
     boot-mode: vagrant
     ssh-user: vagrant
     ssh-timeout: 300
     machine-type: pc-q35-8.2
     disk-model: virtio-scsi
     firmware: /usr/share/OVMF/OVMF_CODE_4M.ms.fd
     firmware-vars-template: /usr/share/OVMF/OVMF_VARS_4M.ms.fd
     clock-offset: localtime
     hyperv: true
     smm: true
     tpm: true

See Also
--------

:manpage:`vmocs(1)`, :manpage:`vmocs-template(1)`, :manpage:`vmocs.yaml(5)`
