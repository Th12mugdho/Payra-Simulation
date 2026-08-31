.PHONY: deps python install-core install-full build-px4 build-winch preflight check

deps:
	./setup/install_project_dependencies.sh
python:
	./setup/setup_python.sh
install-core:
	./setup/install_model.sh core
install-full:
	./setup/install_model.sh full
build-px4:
	$(MAKE) -C $${PX4_ROOT:-$$HOME/src/PX4-Autopilot} px4_sitl
build-winch:
	./setup/build_winch_bridge.sh
preflight:
	./scripts/preflight.sh
check:
	./scripts/static_check.sh
