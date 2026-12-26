"""A tiny file server for the Relapse demo: serves one public folder, nothing else."""
import os

PUBLIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "public")


def check_inside(folder, path):
    """Refuse any path that leads outside the folder."""
    folder, path = os.path.realpath(folder), os.path.realpath(path)
    if os.path.commonpath([folder, path]) != folder:
        raise ValueError("That file is not in the public folder.")


def _path(name):
    path = os.path.join(PUBLIC, name)
    check_inside(PUBLIC, path)
    return path


def serve(name):
    """Return the text of a file in the public folder."""
    with open(_path(name), encoding="utf-8") as handle:
        return handle.read()


def list_files():
    """Names of the files in the public folder, sorted."""
    return sorted(os.listdir(PUBLIC))


def file_size(name):
    """Size in bytes of a file in the public folder."""
    return os.path.getsize(_path(name))


def serve_upper(name):
    """Return the text of a public file, in capital letters."""
    return serve(name).upper()
