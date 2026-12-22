#!/bin/bash
# ovf_fresh.sh <build folder> - run before 'verilator': makes sure that every edited file is compiled.
# Verilator 5.054 skips the compile when a file was saved less than about 20 s after the version it compiled, or when
# an older file was copied back. So compare size and time here; if one differs, Verilator's record is moved aside.
for rec in "${1:-obj_dir}"/*__verFiles.dat; do
  [ -f "$rec" ] || continue
  while read -r kind size ino ct ctn mt mtn hash name; do
    [ "$kind" = S ] || continue
    name=${name//[$'\r"']/}; name=${name//\\//}
    [ "$(stat -L -c '%s %Y' "$name" 2>/dev/null)" = "$size $mt" ] || { mv -f "$rec" "$rec.old"; break; }
  done < "$rec"
done
exit 0
