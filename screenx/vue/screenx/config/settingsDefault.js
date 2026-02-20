import simpleForms from "./simpleForms.js";
import ScreenxTemplate from "../ScreenxTemplate.vue"

export default {
    template: ScreenxTemplate,
    colors: {
        primary   : '#444444',
        secondary : '#888888',
        accent    : '#9AD51B',

        dark      : '#333333',

        positive  : '#9AD51B',
        negative  : '#f22930',
        info      : '#0093dd',
        warning   : '#f5b811',
    },
    simpleForms,
    structure: null,
    imports: null,
    curves: true,
    globalComponents: [],
}