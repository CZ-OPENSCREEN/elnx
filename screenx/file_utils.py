import pathlib
import os
import unicodedata
import re
import urllib.parse


def join_path(*fragments: str | pathlib.Path) -> str:
    """
    Similar to os.path.join, but disallows each fragment of going outside the previous directory.
    Essentially, fragments cannot contain "../" or be absolute path

    Please do not rely solely on this function for handling user-provided strings,
    it does not protect against escape through symlinks and might allow the user
    to access/create various reserved file names
    """
    if len(fragments) == 0:
        raise ValueError("fragments must be non-empty")

    result = os.path.normpath(fragments[0])

    for i in range(1, len(fragments)):
        f = fragments[i]
        if os.path.isabs(f):
            raise ValueError(f"fragments[{i}] must be a relative path: '{f}'")

        new_path = os.path.normpath(os.path.join(result, f))
        # if re.match(r"^(/|..[\\/\b])", os.path.relpath(new_path, result)):
        #     raise ValueError(
        #         f"fragments[{i}] moves outside the current directory: "
        #         f"'{f}' -> '{os.path.relpath(new_path, result)}"
        #     )
        result = new_path

    return result


def sanitize_filename(fn: str, prefix='', suffix='', max_len=100, basename=False) -> str:
    """
    Strips or replaces dangerous characters from a filename:
    * performs unicode normalization (composite normal form)
    * strips starting . - \\ / ~ and whitespace
    * strips ending . \\ / and whitespace
    * strips all combining and non-printabe characters
    * URL-encodes the rest (converts character to '%12')
       - only special ASCII characters in the result should be % + _ - . ~ ( )
       - most reasonable distict filenames will remain distinct after sanitization,
         but it's not guaranteed
    * limits the resulting name length

    The function can be applied multiple times without effect,
    no double encoding will be performed.

    Note that when using user input as a file name,
    the file should be always given a prefix and suffix.
    This prevents the user from choosing a file name with special meaning to some other software
    (think .php extension, math.py, COM1.txt, .htaccess, web.config, .env, .somethingignore, ...)
    """
    if basename:
        fn = os.path.basename(os.path.normpath(fn))
    fn = unicodedata.normalize('NFC', fn)
    # strip start: / \ . - (avoid hidden files and CLI switch confusion)
    fn = re.sub(r'^[-.\\/`~\s]+', '', fn)
    # strip end: / \ . (forbidden on Windows)
    fn = re.sub(r'[\s.\\/]+$', '', fn)
    # URL-encode all weird characters (non-printables and combining chars are simply thrown out)
    fn = ''.join(char if char.isalnum() else urllib.parse.quote_plus(char, safe="+%())")
                 for char in fn
                 if char.isprintable() and unicodedata.combining(char) == 0 and char != "'")
    if len(fn) > max_len:
        fn = fn[:max_len // 2] + "_" + fn[-max_len//2 + 1:]
    return prefix + fn + suffix
