# Test output_stage.v on its own:  cd test/output_stage && make
SIM ?= icarus
TOPLEVEL_LANG ?= verilog
WAVES = 1

SRC_DIR = $(PWD)/../../src

# Only the output stage is compiled
VERILOG_SOURCES = $(SRC_DIR)/output_stage.v

# dut in the Python test is the output_stage module itself
TOPLEVEL = output_stage

# Runs the tests in test_output_stage.py
COCOTB_TEST_MODULES = test_output_stage

# Build files stay inside this folder
SIM_BUILD = sim_build

include $(shell cocotb-config --makefiles)/Makefile.sim
