"""Desktop example with automatic subtitle discovery disabled."""

if __package__:
    from .demo_native_window import main
else:
    from demo_native_window import main


if __name__ == "__main__":
    main(quick=True)
