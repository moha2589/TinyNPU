SIM ?= icarus
TOPLEVEL_LANG ?= verilog
WAVES = 1
SRC_DIR = $(PWD)/../../src
VERILOG_SOURCES = $(SRC_DIR)/spi.v
TOPLEVEL = spi
COCOTB_TEST_MODULES = test_spi
SIM_BUILD = sim_build
include $(shell cocotb-config --makefiles)/Makefile.sim
