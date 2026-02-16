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
require("@screenx/core/assets/fontawesome/css/brands.min.css");
// import apps from "/config/apps";
import apps from "@screenx/core/config/apps"
import fab from "./composables/fab";
import {hasKey, getSettings} from "@screenx/core/utils";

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

    const fabVals = fab();
    app.provide("fab", fabVals);

    const settings = getSettings();
    app.use(Quasar, quasarUserOptions);
    const template = settings.template.constructor === Promise ? defineAsyncComponent(
        ()=>settings.template
    ) : settings.template;
    app.component("ScreenxTemplate", template);
    app.component("QList", QList);
    for(const [name, comp] of settings.globalComponents){
        app.component(name, comp);
    }
    app.mount('#app');
});