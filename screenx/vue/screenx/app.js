import { createApp, defineAsyncComponent } from 'vue';
import { Quasar, QList} from 'quasar';
import quasarUserOptions from './quasar-user-options';
import initData from "@screenx/core/initData";
// require("@screenx/core/assets/fontawesome/css/all.min.css");
require("@screenx/core/assets/fontawesome/css/fontawesome.min.css");
require("@screenx/core/assets/fontawesome/css/solid.min.css");
require("@screenx/core/assets/fontawesome/css/regular.min.css");
require("@screenx/core/assets/fontawesome/css/light.min.css");
require("@screenx/core/assets/fontawesome/css/duotone.min.css");
// import apps from "/config/apps";
import apps from "@screenx/core/config/apps";

import {hasKey, getSettings} from "@screenx/core/utils";

// import {ObserveVisibility} from 'vue-observe-visibility';

// console.log(process.env);

initData().then(props=>{
    let rootComp;
    if(hasKey(apps, props.app)){
        rootComp = defineAsyncComponent(()=>apps[props.app]);
    }
    else{
        rootComp = defineAsyncComponent(
            async function(){
                const mdl = props.module == "screenx" ? "core" : props.module;
                const a = await import(`@screenx/${mdl}/config/apps`);
                return a.default[props.app];
            }
        );
    
    }
    const provide = props.provide || {};
    delete props.provide;
    const app = createApp(rootComp, props);
    for(const p of Object.keys(provide)){
        app.provide(p, provide[p]);
    }
    // const settings = require(process.env.VUE_APP_SETTINGS).default;
    // app.provide('settings', settings.default);
    const settings = getSettings();
    // app.directive('observe-visibility', {
    //     beforeMount(el, binding, vnode){
    //         vnode.context = binding.instance;
    //         ObserveVisibility.bind(el, binding, vnode);
    //     },
    //     updated: ObserveVisibility.update,
    //     unmounted: ObserveVisibility.unbind,
    // });
    app.use(Quasar, quasarUserOptions);
    app.component(
        "ScreenxTemplate",
        defineAsyncComponent(()=>settings.template),
    );
    app.component("QList", QList);
    app.mount('#app');
});