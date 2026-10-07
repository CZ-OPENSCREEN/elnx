import 'quasar/dist/quasar.css';
import iconSet from 'quasar/icon-set/fontawesome-v5.js';
import {Notify, Loading, Cookies, Dialog} from 'quasar';
export default {
    config: {
        animations: 'all',
        brand: {
            primary   : '#444444',
            secondary : '#888888',
            accent    : '#9AD51B',

            dark      : '#333333',

            positive  : '#9AD51B',
            negative  : '#f22930',
            info      : '#0093dd',
            warning   : '#f5b811',
        },
        screen: {
            bodyClasses: true,
        },
    },

    plugins: {
        Notify,
        Loading,
        Cookies,
        Dialog,
    },
    iconSet: iconSet
}
