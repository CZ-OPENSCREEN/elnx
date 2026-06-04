import 'quasar/dist/quasar.css';
import iconSet from 'quasar/icon-set/fontawesome-v5.js';
import {Notify, Loading, Cookies, Dialog} from 'quasar';
import {getSettings} from "@screenx/core/utils.js";

// To be used on app.use(Quasar, { ... })
export default {
    config: {
        animations: 'all',
        brand: {
            /*primary: '#f6a828',
            // primary: '#1976d2',
            secondary: '#26A69A',
            accent: '#9C27B0',

            dark: '#1d1d1d',

            positive: '#21BA45',
            negative: '#C10015',
            info: '#31CCEC',
            warning: '#F2C037'*/
            ...getSettings().colors
            // primary   : '#444444',
            // secondary : '#888888',
            // accent    : '#9AD51B',

            // dark      : '#333333',

            // positive  : '#9AD51B',
            // negative  : '#f22930',
            // info      : '#0093dd',
            // warning   : '#f5b811',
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
