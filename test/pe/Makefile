# Test PE.v on its own:  cd test/pe && make
SIM ?= icarus
TOPLEVEL_LANG ?= verilog
WAVES = 1

SRC_DIR = $(PWD)/../../src

# Only the PE is compiled
VERILOG_SOURCES = $(SRC_DIR)/PE.v

# dut in the Python test is the PE module itself
TOPLEVEL = PE

# Runs the tests in test_pe.py
COCOTB_TEST_MODULES = test_pe

# Build files stay inside this folder
SIM_BUILD = sim_build

include $(shell cocotb-config --makefiles)/Makefile.sim
