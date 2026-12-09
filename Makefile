PYTHON ?= python3
RUFF = uvx --from ruff==0.17.6 ruff
EDITION_TESTS = tests/test_flight_delivery.py tests/test_homecoming.py tests/test_edition_imports.py tests/test_release_manifest.py tests/test_render_contract.py tests/test_royal_sources.py
SOURCES = production tools/check_project.py tests/check_frames.py tests/smoke_native.py $(EDITION_TESTS)

.PHONY: check format verify-deliveries
check:
	$(RUFF) check --config production/ruff.toml $(SOURCES)
	$(RUFF) format --check --config production/ruff.toml $(SOURCES)
	$(PYTHON) -B tools/check_project.py
	PYTHONPATH=tests $(PYTHON) -B -m unittest $(basename $(notdir $(EDITION_TESTS)))

format:
	$(RUFF) format --config production/ruff.toml $(SOURCES)

verify-deliveries:
	$(PYTHON) -B tools/check_project.py --deliveries

NATIVE_SOURCES = production/FirstLightConstellations/replay.m production/FirstLightAwardFlight/encode.m
FRAMEWORKS = Foundation AVFoundation CoreMedia CoreVideo IOSurface OpenGL

.PHONY: native
native: .build/native/concert.dylib

.build/native/concert.dylib: $(NATIVE_SOURCES) Makefile
	@mkdir -p $(@D)
	@set -e; tmp="$@.$$$$"; trap 'rm -f "$$tmp"' EXIT; \
	xcrun clang -dynamiclib -fobjc-arc -O3 -Wno-deprecated-declarations \
		-install_name @rpath/concert.dylib $(NATIVE_SOURCES) \
		$(addprefix -framework ,$(FRAMEWORKS)) -o "$$tmp"; mv -f "$$tmp" "$@"

RENDER_PYTHON ?= $(HOME)/Projects/concert-backdrops/.venv/bin/python
.PHONY: check-native
check-native: native
	"$(RENDER_PYTHON)" -B tests/smoke_native.py

.PHONY: check-frames
check-frames:
	"$(RENDER_PYTHON)" -B tests/check_frames.py
