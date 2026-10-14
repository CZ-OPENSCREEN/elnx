import { createApp, defineAsyncComponent } from 'vue';
import { Quasar, QList, extend} from 'quasar';
import quasarUserOptions from './quasar-user-options.js';
import initData from "./initData.js";
import {setFormCfg} from "@maddogcz/djangoforms";
import "./assets/fontawesome/css/fontawesome.min.css";
import "./assets/fontawesome/css/solid.min.css";
import "./assets/fontawesome/css/regular.min.css";
import "./assets/fontawesome/css/light.min.css";
import "./assets/fontawesome/css/duotone.min.css";
import "./assets/fontawesome/css/brands.min.css";
// import apps from "/config/apps";
// import apps from "./config/apps.js"
import fab from "./composables/fab.js";
import sfs from "./config/simpleForms";
import formCfg from "./config/djangoforms.js";
import {processGlobImport} from "./utils.js";

import baseTemplate from "./ScreenxTemplate.vue";

const apps = processGlobImport(/\/packages\/(\w+)\/config\/apps\.js/, import.meta.glob("/packages/*/config/apps.js"));
// import sxcmapps from "@screenx/sxcm/config/apps.js";

export default function({
    colors=null,
    template=baseTemplate,
    simpleForms=null,
    structure=null,
    globalComponents=null,
    loading=null,
}={}){

    setFormCfg(formCfg.formCfg);
    let _simpleForms = sfs;
    if(simpleForms){
        _simpleForms = extend(true, {}, sfs, simpleForms);
    }
    initData().then(props=>{
        const rootComp = defineAsyncComponent(async function(){
            return (await apps[(props.module == "screenx" ? "core" : props.module) || "core"]()).default[props.app]();
        });
        const provide = props.provide || {};
        delete props.provide;
        const app = createApp(rootComp, props);
        for(const p of Object.keys(provide)){
            app.provide(p, provide[p]);
        }

        const fabVals = fab();
        app.provide("fab", fabVals);
        app.provide("simpleForms", _simpleForms);
        app.provide("structure", structure);
        const _colors = {...quasarUserOptions.config.brand, ...(colors || {})};
        app.provide("colors", _colors);
        app.provide("loading", loading || {});

        quasarUserOptions.config.brand = _colors;
        app.use(Quasar, quasarUserOptions);

        app.component("ScreenxTemplate", template);
        app.component("QList", QList);

        for(const [name, comp] of (globalComponents || [])){
            app.component(name, comp);
        }
        app.mount('#app');
    });
}
