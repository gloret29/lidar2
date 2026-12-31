#!/bin/bash
# Collisions entre pièces : tête à 0, 45, 90, 135, 182 et 186 degrés, puis pièces fixes.
cd "$(dirname "$0")/../openscad"
T=$(mktemp -d)
un() {
    r=$(openscad -D cas=$1 -D psi=$2 -o $3/$1_$2.stl collisions.scad 2>&1)
    if grep -qi 'top level object is empty' <<<"$r"; then echo "cas $1 psi $2 : libre"
    elif [ -s $3/$1_$2.stl ]; then
        python3 -I - "$3/$1_$2.stl" "$1" "$2" <<'P'
import re, sys
v = [tuple(map(float, m)) for m in re.findall(r'vertex (\S+) (\S+) (\S+)', open(sys.argv[1]).read())]
t = [v[i:i + 3] for i in range(0, len(v), 3)]
if not v: sys.exit(print('cas %s psi %s : libre' % (sys.argv[2], sys.argv[3])))
vol = sum(a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])
          for a, b, c in t) / 6
print('cas %s psi %s : CONTACT %.1f mm3,' % (sys.argv[2], sys.argv[3], vol),
      ' '.join('%s %.1f..%.1f' % (n, min(p[i] for p in v), max(p[i] for p in v)) for i, n in enumerate('xyz')))
P
    else echo "cas $1 psi $2 : ERREUR"; tail -2 <<<"$r"; fi
}
export -f un
{ for p in 0 45 90 135 182 186; do echo 0 $p; echo 1 $p; done; for c in 2 3 4 5 6; do echo $c 0; done; } \
  | xargs -P2 -L1 bash -c 'un $0 $1 '"$T"
rm -r "$T"
