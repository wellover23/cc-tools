#!/bin/sh
# bin/ のコマンドを ~/.local/bin（または $PREFIX/bin）にシンボリックリンクで入れる。
# リンクなので、このリポジトリを git pull すればそのまま更新される。
set -eu
here=$(cd "$(dirname "$0")" && pwd)
dest=${PREFIX:-$HOME/.local}/bin
mkdir -p "$dest"
for cmd in cc-listen cc-run cc-stress; do
    ln -sfn "$here/bin/$cmd" "$dest/$cmd"
    echo "installed: $dest/$cmd -> $here/bin/$cmd"
done
case ":$PATH:" in
    *":$dest:"*) ;;
    *) echo "注意: $dest が PATH に入っていません" ;;
esac
