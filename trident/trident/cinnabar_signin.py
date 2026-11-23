"""Cinnabar accounts aren't part of the public build; setup and Settings fall back to a local account."""
def view(done, signup=False): raise ImportError("Cinnabar accounts aren't part of this build.")
def save(d, home=None): pass
