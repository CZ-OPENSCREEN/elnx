# ELNX

ELNX is a user-friendly electronic laboratory notebook. Researchers can organize experiments into projects, record methods and results in notebook entries, and attach files. The application also lets teams book shared equipment and rooms and see who is available on the lab calendar.

ELNX is a self-hosted web application. Researchers only need a web browser, and your organization maintains complete data sovereignty.

ELNX is developed and used at the Institute of Molecular Genetics of the Czech Academy of Sciences.

- [Install and run ELNX](INSTALLATION.md) with Docker or Podman.
- [Run ELNX locally](CONTRIBUTING.md) to work on the Django backend or Vue frontend.


## License

ELNX code is licensed under the [MIT License](LICENSE). Third-party components retain their respective licenses.
The frontend bundles TinyMCE 8 and is distributed under [GPL-2.0-or-later](https://www.gnu.org/licenses/old-licenses/gpl-2.0.html).
The published container images include additional GPL-licensed dependencies.
ELNX source code is available for each release in this repository.

<details>
<summary>Third-party notices for vendored assets</summary>

- **Antu TeX logo** by Fabián Alexis. Used unchanged under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). [Source](https://commons.wikimedia.org/wiki/File:Antu_TeX_logo.svg).
- **RGB color parser** by Stoyan Stefanov. [Vendored source](screenx/vue/screenx/utils_colors.js). [Original source](https://www.phpied.com/rgb-color-parser-in-javascript/).

</details>
