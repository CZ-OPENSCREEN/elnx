import 'quasar/dist/quasar.css';
import '@quasar/extras/material-symbols-outlined/material-symbols-outlined.css';
import '@quasar/extras/mdi-v7/mdi-v7.css';
import iconSet from 'quasar/icon-set/material-symbols-outlined.js';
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
