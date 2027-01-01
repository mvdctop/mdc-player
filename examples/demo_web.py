"""Run the same Starlette player in a normal browser instead of pywebview."""

if __package__:
    from .starlette_demo import main
else:
    from starlette_demo import main


if __name__ == "__main__":
    main(default_port=18081)
