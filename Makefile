SRC := markdown_Autonomous_Warehouse_Robot_using_Deep.txt
OUT := index.html

.PHONY: all clean

all: $(OUT)

$(OUT): $(SRC)
	python make_wrapper.py "$<" "$@"

clean:
	del /Q "$(OUT)" 2>NUL