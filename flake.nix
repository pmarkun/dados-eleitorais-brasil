{
  description = "Pipeline reproduzível de dados eleitorais e territoriais";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { nixpkgs, ... }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };
    in {
      devShells.${system}.default = pkgs.mkShell {
        packages = with pkgs; [
          python313
          uv
          ruff
          gdal
          geos
          proj
          pkg-config
        ];

        shellHook = ''
          export UV_PROJECT_ENVIRONMENT="$PWD/.venv"
          export UV_CACHE_DIR="/tmp/numerosdasorte-uv-cache"
          export UV_LINK_MODE="copy"
          export MPLCONFIGDIR="/tmp/numerosdasorte-matplotlib"
        '';
      };
    };
}
