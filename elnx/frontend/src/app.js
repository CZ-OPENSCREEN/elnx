import { createApp, defineAsyncComponent } from 'vue';
import { Quasar } from 'quasar';
import quasarUserOptions from './quasar-user-options';
import initData from "@screenx/core/initData";
require("@screenx/core/assets/fontawesome/css/fontawesome.min.css");
require("@screenx/core/assets/fontawesome/css/solid.min.css");
require("@screenx/core/assets/fontawesome/css/regular.min.css");
require("@screenx/core/assets/fontawesome/css/light.min.css");
require("@screenx/core/assets/fontawesome/css/duotone.min.css");
import apps from "/config/apps";

import {ObserveVisibility} from 'vue-observe-visibility';

initData().then(props=>{
    const app = createApp(
        defineAsyncComponent({
            loader: ()=>apps[props.app]
        }),
        props,
    );
    app.directive('observe-visibility', {
        beforeMount(el, binding, vnode){
            vnode.context = binding.instance;
            ObserveVisibility.bind(el, binding, vnode);
        },
        updated: ObserveVisibility.update,
        unmounted: ObserveVisibility.unbind,
    });
    app.use(Quasar, quasarUserOptions);
    app.mount('#app');
});