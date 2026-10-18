"""Private stdio entry point; no network listener and no credentials on stdout."""
import sys

if __name__=='__main__':
    protocol=sys.stdout
    sys.stdout=sys.stderr
    import main
    main.main(desktop_output=protocol)
