# Environment for the v3 mappings: python 3.13 with map2 3.x (built from the committed `master`
# of a local map2 checkout), the libraries the apps use and the tools they call.
#
#   nix-shell --run "python pc.py"            # what run.sh does
#   nix-shell --run "python -m pytest tests"  # the test suite
#   nix-shell --arg map2Ref '"some-branch"'   # build another branch
#   MAP2_REPO=/path/to/map2 nix-shell         # map2 checkout elsewhere (default ~/project/map2)
#   cached-nix-shell ...                      # same, near-instant when nothing changed (run.sh uses it)
{
  pkgs ? import <nixpkgs> { },
  map2Repo ?
    let
      env = builtins.getEnv "MAP2_REPO";
    in
    if env != "" then env else builtins.getEnv "HOME" + "/project/map2",
  map2Ref ? "master",
}:

let
  py = pkgs.python313.pkgs;

  map2 = py.buildPythonPackage {
    pname = "map2";
    version = "3.0.1";
    pyproject = true;
    # committed state only (uncommitted changes in the checkout are ignored); re-read on each run,
    # so a new commit on the ref gets built automatically
    src = builtins.fetchGit {
      url = map2Repo;
      ref = map2Ref;
    };
    cargoDeps = pkgs.rustPlatform.importCargoLock { lockFile = "${map2.src}/Cargo.lock"; };
    nativeBuildInputs = [
      pkgs.rustPlatform.cargoSetupHook
      pkgs.rustPlatform.maturinBuildHook
      pkgs.pkg-config
    ];
    # evdev-sys links the system libevdev via pkg-config (no need for its git submodule)
    buildInputs = with pkgs; [
      libevdev
      libxkbcommon
      udev
    ];
    pythonImportsCheck = [ "map2" ];
    doCheck = false;
  };

  # CFFI wrapper (module `hidapi`) used by the vendored pydualsense; dlopens libhidapi at runtime
  hidapi_usb = py.buildPythonPackage {
    pname = "hidapi-usb";
    version = "0.3.1";
    format = "setuptools";
    src = pkgs.fetchurl {
      url = "https://files.pythonhosted.org/packages/source/h/hidapi-usb/hidapi-usb-0.3.1.tar.gz";
      sha256 = "04ycd3wi0kpajh0anrijhf56hgxp6iwmcmf35bnc9diaji2byzj4";
    };
    propagatedBuildInputs = [ py.cffi ];
    doCheck = false;
  };

  python = pkgs.python313.withPackages (_: [
    map2
    hidapi_usb
    py.opencv4
    py.numpy
    py.requests
    py.pytest
  ]);
in
pkgs.mkShell {
  packages = with pkgs; [
    python
    tesseract # lib.kit.ocr
    grim # lib.kit.screen
    libnotify # lib.kit.notify
    wl-clipboard
  ];
  XKB_CONFIG_ROOT = "${pkgs.xkeyboard_config}/share/X11/xkb";
  LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath [
    pkgs.hidapi
    pkgs.libusb1
    pkgs.udev
  ];
}
