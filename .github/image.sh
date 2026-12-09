#!/usr/bin/env bash
# One job of .github/workflows/build.yml: IMAGE in the registry under its
# tag, built and pushed here when the registry lacks it.
set -euo pipefail
image=${1:?IMAGE}
ref=$(./build.sh ref "$image")
echo "$GH_TOKEN" | docker login ghcr.io -u "$GH_ACTOR" --password-stdin
if docker manifest inspect "$ref" > /dev/null 2>&1; then
    echo "== $ref is in the registry"
    exit 0
fi
# room for the build: the runner's preinstalled toolchains are not needed
sudo rm -rf /usr/share/dotnet /usr/local/lib/android /opt/ghc /opt/hostedtoolcache/CodeQL \
    /usr/local/share/boost /usr/share/swift
docker system prune -af > /dev/null
df -h /
./build.sh "$image"
for as in "${ref##*:}" latest "$(date -u +%Y%m%d)"; do
    docker tag "$ref" "$REGISTRY/$image:$as"
    docker push -q "$REGISTRY/$image:$as"
done
