#!/usr/bin/env bash
# Build the base images, in layer order (README.md):
#
#   ./build.sh [IMAGE...]     # default: both
#   ./build.sh tag IMAGE      # the tag IMAGE has in the registry
#   ./build.sh base IMAGE     # the image of ours IMAGE is built on
#   ./build.sh ref IMAGE      # REGISTRY/IMAGE:TAG, the name it is built as
#
# An image's tag is a digest of what it is built from, as committed: its
# Containerfile's directory, the files the Containerfile copies and the tag
# of its base. The same inputs give the same tag on every host, so whoever
# builds on a base names it by the tag of the tree it was built from.
#
# An image is built as REGISTRY/IMAGE under that tag (and as :latest), FROM
# its base's name and tag there: a base this host lacks is pulled. REGISTRY
# defaults to ghcr.io/saperant; ENGINE picks the container tool (default:
# podman, else docker when podman is not installed; with CONTAINER_HOST set,
# `podman --remote`).
set -euo pipefail
cd "$(dirname "$0")"
REGISTRY=${REGISTRY:-ghcr.io/saperant}
SOURCE=${SOURCE:-https://github.com/saperant/cascode-container}
if [ -z "${ENGINE:-}" ]; then
    ENGINE="podman"
    [ -n "${CONTAINER_HOST:-}" ] && ENGINE="podman --remote"
    [ -z "${CONTAINER_HOST:-}" ] && ! command -v podman >/dev/null && command -v docker >/dev/null \
        && ENGINE="docker"
fi
IMAGES="cascode-tools-base cascode-dev-base"

base_of() {  # the image of ours an image is built on (none: nothing)
    case $1 in
        cascode-tools-base) ;;
        cascode-dev-base) echo cascode-tools-base ;;
        *) echo "no image $1" >&2; exit 2 ;;
    esac
}

containerfile() { echo "images/${1#cascode-}/Containerfile"; }

tag_of() {
    local file base
    file=$(containerfile "$1")
    base=$(base_of "$1")
    local -a inputs=("$(dirname "$file")")
    # shellcheck disable=SC2207  # the sources of each COPY: every word but the last
    # (not of a COPY --from a stage: the Containerfile, an input already, builds it)
    inputs+=($(awk '$1 == "COPY" && $2 !~ /^--from=/ { for (i = 2; i < NF; i++) if ($i !~ /^--/) print $i }' "$file"))
    {
        echo "$1"
        [ -n "$base" ] && tag_of "$base"
        git ls-files -s -- "${inputs[@]}"
    } | sha256sum | cut -c1-12
}

ref() { echo "$REGISTRY/$1:$(tag_of "$1")"; }

build() {
    local name=$1 base
    base=$(base_of "$name")
    local -a args=()
    [ -n "$base" ] && args+=("--build-arg=BASE=$(ref "$base")")
    echo "== $(ref "$name")"
    $ENGINE build -t "$(ref "$name")" -t "$REGISTRY/$name:latest" \
        --label "org.opencontainers.image.source=$SOURCE" \
        -f "$(containerfile "$name")" "${args[@]}" .
}

case ${1:-} in
    tag) tag_of "${2:?tag IMAGE}"; exit ;;
    base) base_of "${2:?base IMAGE}"; exit ;;
    ref) ref "${2:?ref IMAGE}"; exit ;;
esac
[ $# -eq 0 ] && set -- $IMAGES
for image in "$@"; do
    base_of "$image" > /dev/null
    build "$image"
done
