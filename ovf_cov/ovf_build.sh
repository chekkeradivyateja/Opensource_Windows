#!/bin/bash
# ovf_build.sh - used by the Makefile templates: compile with assertion counters and/or the waveform module.
#
#   ovf_build.sh [--count] [--top TOP] [--waves TOP] <source files and +incdir+...> -- <compile command with @FILES@>
#
#   --count       compile copies of the sources with counters for assertions and state machines (ovf_cov.py prepare)
#   --top TOP     with --count: save the coverage of every instance separately (Verilator merges them without this)
#   --waves TOP   add the module that saves the waveform of TOP (ovf_wave.py module)
# The source files are never changed; everything is written to ovf_src/. If the copies do not compile, the original
# files are compiled: their error is shown, or, if they are good, only the assertion results are missing in the report.
HERE=$(dirname "$0"); OUT=ovf_src; COUNT=0; TOP=""; INST=""; FILES=()
while [ $# -gt 0 ]; do
  case "$1" in
    --count) COUNT=1 ;;
    --waves) TOP=$2; INST=$2; shift ;;
    --top) INST=$2; shift ;;
    --) shift; break ;;
    *) FILES+=("$1") ;;
  esac
  shift
done
mkdir -p "$OUT" || exit 1

# Is there a module with the name TOP? (A 'bind' to a missing module would hide the error of a wrong TOP.)
has_top() {
  local dirs=() src=() a
  for a in "${FILES[@]}"; do
    case "$a" in
      -*) return 0 ;;                                   # file lists, libraries: let Verilator decide
      +incdir+*) dirs+=("${a#+incdir+}") ;;
      *) [ -f "$a" ] && { src+=("$a"); dirs+=("$(dirname "$a")"); } ;;
    esac
  done
  local word="(^|[^[:alnum:]_])(module|program|interface|checker)[[:space:]]+((automatic|static)[[:space:]]+)?$INST([^[:alnum:]_]|\$)"
  find_top() { sed 's://.*::' "$@" 2>/dev/null | tr '\r\n' '  ' | grep -E "$word" >/dev/null; }
  [ ${#src[@]} = 0 ] && return 0
  find_top "${src[@]}" && return 0
  for a in "${dirs[@]}"; do [ -f "$a/uvm_pkg.sv" ] || { find_top "$a"/*.sv "$a"/*.v "$a"/*.svh "$a"/*.vh && return 0; }; done
  return 1
}
if [ -n "$INST" ] && ! has_top; then
  echo "== Note: no module '$INST' in your files. Check TOP (the name of the testbench module)."
  TOP=""; INST=""
fi
WAVE=(); [ -n "$TOP" ] && { WAVE=("$(python3 "$HERE/ovf_wave.py" module --top "$TOP" -o "$OUT/ovf_waves.sv" | tr -d '\r')"); [ -s "$OUT/ovf_waves.sv" ] || exit 1; }
if [ $COUNT = 1 ] && [ -n "$INST" ]; then
  cat > "$OUT/ovf_instances.tmp" <<EOF
// made by ovf_build.sh: coverage of every instance separately
/*verilator tracing_off*/ /*verilator lint_off TIMESCALEMOD*/
module ovf_instances;
  /*verilator coverage_off*/
  initial \$c("vlSymsp->_vm_contextp__->coveragep()->forcePerInstance(true);");
endmodule
/*verilator tracing_on*/ /*verilator lint_on TIMESCALEMOD*/
bind $INST ovf_instances ovf_instances_i ();
EOF
  # unchanged: keep the date, so nothing is compiled again (the Windows tools have no cmp)
  [ "$(cat "$OUT/ovf_instances.tmp")" = "$(cat "$OUT/ovf_instances.sv" 2>/dev/null)" ] || cp "$OUT/ovf_instances.tmp" "$OUT/ovf_instances.sv"
  WAVE+=("$OUT/ovf_instances.sv")
fi

# mawk (Ubuntu) reads a pipe in large blocks; with this option the messages appear at once
AWK=(awk); case "$(awk -W version 2>&1 </dev/null)" in mawk*) AWK=(awk -W interactive) ;; esac

# Errors of the copies are not shown ($1 = 1): the original files are compiled next and show their own.
errors() { "${AWK[@]}" -v hide="$1" 'hide && /^%Error/ { e = 1 } !e { print; fflush() }'; }

# The messages of Verilator about your files, without the C++ compiler lines (all lines are in ovf_src/build.log).
readable() {
  "${AWK[@]}" -v hide="$1" 'hide && /^%Error/ { e = 1 } e { next }
    /^[ \t]/ { if (!cpp) { print; fflush() } next }
    /^(g\+\+|ccache|clang|make|rm |echo |ar |ranlib |python|In file included|test |cp |mv |\/)/ || /: (warning|note|error): / || /: In (static )?(member )?(function|constructor)/ {
      if (!told) { print "   compiling C++ ..."; fflush(); told = 1 }  cpp = 1; next }
    { cpp = 0; print; fflush() }'
}

compile() {    # compile <files> -- <command>
  local use=() cmd=()
  while [ "$1" != -- ]; do use+=("$1"); shift; done; shift
  for a in "$@"; do if [ "$a" = @FILES@ ]; then cmd+=("${use[@]}"); else cmd+=("$a"); fi; done
  [ "${cmd[0]}" = verilator ] && bash "$HERE/ovf_fresh.sh" obj_dir        # every edit is compiled
  "${cmd[@]}" 2>&1 | tee "$OUT/build.log" | if [ "${cmd[0]}" = verilator ]; then readable $COUNT; else errors $COUNT; fi
  local rc=${PIPESTATUS[0]}
  [ $rc != 0 ] && [ $COUNT = 0 ] && ! grep -q '^%Error: .*:[0-9]*:' "$OUT/build.log" && { echo "== The end of $OUT/build.log:"; tail -25 "$OUT/build.log"; }
  return $rc
}

if [ $COUNT = 1 ]; then
  : > "$OUT/run_options"; : > "$OUT/build.log"
  exec 3>&1
  for FSM in "" --no-fsm; do                                   # second try: without the counters for state machines
    python3 "$HERE/ovf_cov.py" prepare $FSM --lines --out "$OUT" "${FILES[@]}" > "$OUT/files.txt" 2> >(tee "$OUT/prepare.log" >&2) || break
    mapfile -t NEW < <(tr -d '\r' < "$OUT/files.txt")
    # with the limit, a failed assertion does not end the simulation, so its coverage is saved
    compile "${NEW[@]}" "${WAVE[@]}" -- "$@" >&3 && { rm -f "$OUT/counters_off"; echo "+verilator+error+limit+10000" > "$OUT/run_options"; exit 0; }
    grep -q '[1-9][0-9]* state machines' "$OUT/prepare.log"; none=$?
    cp "$OUT/build.log" "$OUT/prepare.log"; exec 3>/dev/null; [ $none = 0 ] || break
  done
  COUNT=0
  compile "${FILES[@]}" "${WAVE[@]}" -- "$@" || exit 1         # an error in your files
  why=$(grep -m1 -E '^%Error|error:|^ovf_cov' "$OUT/prepare.log" | tr -d '\r')
  echo "$why" > "$OUT/counters_off"                            # shown in the reports
  [ -f "$OUT/ovf_assert.json" ] && mv -f "$OUT/ovf_assert.json" "$OUT/ovf_assert.off"
  echo "== Note: compiled without assertion counters, because the tool could not add them to your code:"
  echo "   $why"
  echo "   Simulation and coverage work. Only 'make assert' has no results. Your files are not the problem."
  exit 0
fi
compile "${FILES[@]}" "${WAVE[@]}" -- "$@"
