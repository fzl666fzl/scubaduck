def test_package_exposes_version():
    import scubaduck_local

    assert isinstance(scubaduck_local.__version__, str)
    assert scubaduck_local.__version__
