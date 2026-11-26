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

- **Antu TeX logo** by Fabián Alexis. Used unchanged under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). [Original artwork](https://commons.wikimedia.org/wiki/File:Antu_TeX_logo.svg).
- **Georama**. Copyright © 2020 The Georama Project Authors. [SIL Open Font License 1.1](https://github.com/google/fonts/blob/main/ofl/georama/OFL.txt).
- **Rubik**. Copyright © 2015 The Rubik Project Authors. [SIL Open Font License 1.1](https://github.com/googlefonts/rubik/blob/main/OFL.txt).
- **PrismJS 1.29.0**. Copyright © 2012 Lea Verou. [MIT License](https://github.com/PrismJS/prism/blob/v1.29.0/LICENSE).
- **TinyMCE 6.8.2 skins**. Copyright © 2022 Ephox Corporation DBA Tiny Technologies, Inc. MIT License. The license text is in the [upstream 6.8.2 package](https://www.npmjs.com/package/tinymce/v/6.8.2?activeTab=code).
- **RGB color parser** by Stoyan Stefanov. The [vendored source](screenx/vue/screenx/utils_colors.js) retains the author's notice. [Original source](https://www.phpied.com/rgb-color-parser-in-javascript/).

</details>
