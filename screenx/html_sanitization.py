import nh3
from django.db import models

ALLOWED_TAGS = {*nh3.ALLOWED_TAGS, "video", "audio", "source"}

ALLOWED_ATTRIBUTES = {
    **nh3.ALLOWED_ATTRIBUTES,
    "table": {"data-table-sort", "border", "align"},
    "source": {"src", "type"},
    "video": {"src", "controls", "width", "height"},
    "audio": {"src", "controls"},
    "*": {"style", "title"}
}

ALLOWED_STYLES = {
    # primarily we need to disable position, top, left, right, bottom, z-index, ...
    # also animations, 3D and some other dodgy stuff is out,
    # otherwise this is the list of all properties listed on MDN
    "align-content", "align-items", "align-self",
    "aspect-ratio",
    "backdrop-filter",
    "background", "background-clip", "background-color", "background-image", "background-origin",
    "background-position", "background-repeat", "background-size",
    "border", "border-block", "border-block-color", "border-block-end", "border-block-end-color",
    "border-block-end-style", "border-block-end-width", "border-block-start",
    "border-block-start-color", "border-block-start-style", "border-block-start-width",
    "border-block-style", "border-block-width", "border-bottom", "border-bottom-color",
    "border-bottom-left-radius", "border-bottom-right-radius", "border-bottom-style",
    "border-bottom-width", "border-collapse", "border-color", "border-end-end-radius",
    "border-end-start-radius", "border-image", "border-image-outset", "border-image-repeat",
    "border-image-slice", "border-image-source", "border-image-width", "border-inline",
    "border-inline-color", "border-inline-end", "border-inline-end-color",
    "border-inline-end-style", "border-inline-end-width", "border-inline-start",
    "border-inline-start-color", "border-inline-start-style", "border-inline-start-width",
    "border-inline-style", "border-inline-width", "border-left", "border-left-color",
    "border-left-style", "border-left-width", "border-radius", "border-right",
    "border-right-color", "border-right-style", "border-right-width", "border-spacing",
    "border-start-end-radius", "border-start-start-radius", "border-style", "border-top",
    "border-top-color", "border-top-left-radius", "border-top-right-radius", "border-top-style",
    "border-top-width", "border-width",
    "box-shadow", "box-sizing",
    "break-after", "break-before", "break-inside",
    "caption-side",
    "clip-path", "clip-rule",
    "color", "color-interpolation", "color-interpolation-filters",
    "columns", "column-count", "column-fill", "column-gap", "column-rule", "column-rule-color",
    "column-rule-style", "column-rule-width", "column-span", "column-width",
    "display",
    "empty-cells",
    "flex", "flex-basis", "flex-direction", "flex-flow", "flex-grow", "flex-shrink", "flex-wrap",
    "font", "font-family", "font-feature-settings", "font-kerning", "font-language-override",
    "font-optical-sizing", "font-palette", "font-size", "font-size-adjust",
    "font-smooth Non-standard", "font-stretch Deprecated", "font-style", "font-synthesis",
    "font-synthesis-position Experimental", "font-synthesis-small-caps", "font-synthesis-style",
    "font-synthesis-weight", "font-variant", "font-variant-alternates", "font-variant-caps",
    "font-variant-east-asian", "font-variant-emoji", "font-variant-ligatures",
    "font-variant-numeric", "font-variant-position", "font-variation-settings", "font-weight",
    "gap",
    "grid", "grid-area", "grid-auto-columns", "grid-auto-flow", "grid-auto-rows", "grid-column",
    "grid-column-end", "grid-column-start", "grid-row", "grid-row-end", "grid-row-start",
    "grid-template", "grid-template-areas", "grid-template-columns", "grid-template-rows",
    "height",
    "hyphenate-character", "hyphens",
    "image-orientation", "image-rendering",
    "inline-size",
    "justify-content", "justify-items", "justify-self",
    "letter-spacing",
    "list-style", "list-style-image", "list-style-position", "list-style-type",
    "margin", "margin-block", "margin-block-end", "margin-block-start", "margin-bottom",
    "margin-inline", "margin-inline-end", "margin-inline-start", "margin-left", "margin-right",
    "margin-top",
    "max-block-size", "max-height", "max-inline-size", "max-width",
    "min-block-size", "min-height", "min-inline-size", "min-width",
    "mix-blend-mode",
    "object-fit",
    "order",
    "outline", "outline-color", "outline-offset", "outline-style", "outline-width",
    "overflow", "overflow-wrap", "overflow-x", "overflow-y",
    "padding", "padding-block", "padding-block-end", "padding-block-start", "padding-bottom",
    "padding-inline", "padding-inline-end", "padding-inline-start", "padding-left",
    "padding-right", "padding-top",
    "place-content", "place-items", "place-self",
    "quotes",
    "row-gap",
    "rotate",
    "scale",
    "tab-size",
    "table-layout",
    "text-align", "text-align-last", "text-anchor", "text-box", "text-box-edge", "text-box-trim",
    "text-combine-upright", "text-decoration", "text-decoration-color", "text-decoration-line",
    "text-decoration-skip-ink", "text-decoration-style", "text-decoration-thickness",
    "text-emphasis", "text-emphasis-color", "text-emphasis-position", "text-emphasis-style",
    "text-indent", "text-justify", "text-orientation", "text-overflow", "text-rendering",
    "text-shadow", "text-transform", "text-underline-offset", "text-underline-position",
    "text-wrap", "text-wrap-mode", "text-wrap-style",
    "vertical-align",
    "visibility",
    "white-space", "white-space-collapse",
    "width",
    "word-break",
    "word-spacing",
    "writing-mode",
}

ALLOWED_CLASSES = {
    "img": {"TeXFormula"},
    "pre": {
        "language-bash", "language-c", "language-cpp", "language-css", "language-diff",
        "language-fortran", "language-go", "language-igor", "language-java",
        "language-javascript", "language-json", "language-julia", "language-latex",
        "language-lua", "language-makefile", "language-markup", "language-matlab",
        "language-perl", "language-python", "language-r", "language-ruby", "language-rust",
        "language-sql", "language-tcl", "language-vhdl", "language-yaml"
    }
}

SANITIZER = nh3.Cleaner(
    tags=ALLOWED_TAGS,
    attributes=ALLOWED_ATTRIBUTES,
    url_schemes={"http", "https", "mailto", "tel"},
    allowed_classes=ALLOWED_CLASSES,
    filter_style_properties=ALLOWED_STYLES
)


class SanitizedHtmlField(models.TextField):

    def __init__(
        self,
        *args,
        cleaner: nh3.Cleaner = SANITIZER,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.cleaner = cleaner

    def to_python(self, value):
        value = super().to_python(value)
        return value and self.cleaner.clean(value)

    def from_db_value(self, value, expression, connection):
        return value and self.cleaner.clean(value)
