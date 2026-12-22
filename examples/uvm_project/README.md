# uvm_project: UVM testbench

Same ALU as `sv_project`, verified with a UVM environment (`tb/alu_pkg.sv`: item,
sequences, driver, monitor, scoreboard, coverage subscriber, agent, env, tests) and the
Makefile from `makefile_templates/uvm/` (`sim/`). Tests: `alu_smoke_test`, `alu_random_test`.

    cd sim
    make help
    make regress                       # stage 1: compile + run all tests, REGRESSION PASSED
    make run TEST=alu_random_test WAVES=1 VERBOSITY=UVM_LOW    # stage 2: build with waveforms
    make waves TEST=alu_random_test    # Surfer
    make cov                           # stage 3: build with coverage, run all tests (covergroup 100%)

Explained step by step in `docs/USER_GUIDE.md` (section 8, 10).
