import {ref, inject} from "vue";

import {processGlobImport} from "../utils.js";
import {hoverDropdown} from "./dropdown.js";

const icons = processGlobImport(
    /packages\/(\w+)\/assets\/img\/icons\/([a-zA-Z0-9_-]+)\.svg/,
    import.meta.glob(
        "/packages/*/assets/img/icons/*.svg",
        {eager: true, query: "?no-inline", import: "default"}
    ),
);

export function useNavigation(navigation){
    const nav = ref("home");

    function processNav(navigation){
        // let active = false;
        for(const n of navigation){
            if(n.active){
                nav.value = n.name;
                // active = true;
            }
            for(const c of n.children || []){
                if(c.active){
                    nav.value = n.name;
                    // break
                }
            }
            if(Array.isArray(n.icon)){
                const [imodule, iname] = n.icon;
                if (icons[imodule]?.[iname] == null){
                    throw new Error(`Icon ${imodule}.${iname} doesn't exist`)
                }
                n.icon = `img:${icons[imodule][iname]}`;
            }
            n.style = "";
            if(n.children && n.children.length){
                n.menu = false;
                n.events = hoverDropdown(null, (val)=>{
                    for(const nav of navs.value){
                        if(nav.name == n.name){
                            nav.menu = val;
                        }
                    }
                }, 100);
                processNav(n.children);
            }
            else{
                n.events = {};
            }
        }
        return navigation;
    }

    const navs = ref(processNav(navigation));

    return {nav, navs};
}
