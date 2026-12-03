.PHONY: help deps px4 python airframe plugins install-core install-A install-B preflight check

help:
	@echo "First-time setup:  make px4 deps python airframe plugins"
	@echo "Choose a model:    make install-A | install-B | install-core"
	@echo "Verify:            make preflight | check"

deps:
	./setup/install_project_dependencies.sh
px4:
	./setup/install_px4.sh
python:
	./setup/setup_python.sh
airframe:
	./setup/install_airframe.sh
plugins:
	./setup/build_plugins.sh
	./setup/build_winch_bridge.sh
install-core:
	./setup/install_model.sh core
install-A:
	./setup/install_model.sh full A
install-B:
	./setup/install_model.sh full B
preflight:
	./scripts/preflight.sh
check:
	./scripts/static_check.sh
