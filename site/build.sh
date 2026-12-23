#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
out=build/site
rm -rf "$out"
mkdir -p "$out/examples"

blood build -o build/spruce
blood build spruce.web --target wasm32-unknown-unknown --emit cdylib --opt z -o "$out/spruce.wasm"
chmod 644 "$out/spruce.wasm"

cp -R site/fonts site/app.js site/chart.js site/tint.js site/style.css site/mark.svg site/sitemap.xml site/card.png site/touch.png web/spruce.js "$out"
cp examples/shop.spr examples/ledger.spr examples/sort.spr examples/tides.spr examples/primes.spr "$out/examples"

session=$(mktemp)
trap 'rm -f "$session"' EXIT
build/spruce debug examples/shop.spr continue 'break 7' reverse 'watch stock' reverse 'watch stock' reverse 'watch stock' |
    sed 's/&/\&amp;/g; s/</\&lt;/g' > "$session" || :
sed -e "/^{{shop}}\$/{" -e "r examples/shop.spr" -e "d" -e "}" \
    -e "/^{{session}}\$/{" -e "r $session" -e "d" -e "}" site/index.html > "$out/index.html"
