"""Standalone command-line interface for anac-fetcher."""

from quantilica.core.standalone import load_host_app, standalone_main

app, _PLUGIN_ERROR = load_host_app(f"{__package__}.plugin")


def main(argv: list[str] | None = None) -> None:
    """Execute the command-line interface.

    Args:
        argv: Optional list of command-line arguments. If None, uses sys.argv.
    """
    standalone_main(app, _PLUGIN_ERROR, install_name="anac", argv=argv)


if __name__ == "__main__":
    main()
