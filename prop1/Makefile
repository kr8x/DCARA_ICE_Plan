PYTHON      := python3
DB          := dcaraicedb.csv
SRC         := src/convert.py
TDL_DIR     := tdl
OUT_DIR     := output
ZIP_NAME    := DCARA_ICE_PLAN.zip

# Add new formats here as <name>.tdl files land in tdl/
FORMATS     := chirp rtsystems uvpro

OUTPUTS     := $(foreach f,$(FORMATS),$(OUT_DIR)/$(f).csv)

.PHONY: all clean zip

all: zip

$(OUT_DIR):
	mkdir -p $(OUT_DIR)

$(OUT_DIR)/%.csv: $(TDL_DIR)/%.tdl $(DB) $(SRC) | $(OUT_DIR)
	$(PYTHON) $(SRC) --db $(DB) --tdl $< --out $@

zip: $(OUTPUTS)
	cd $(OUT_DIR) && zip -j ../$(ZIP_NAME) *.csv

clean:
	rm -rf $(OUT_DIR) $(ZIP_NAME)
