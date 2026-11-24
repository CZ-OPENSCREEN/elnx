import {onMounted} from "vue";
import {Notify} from "quasar";

export function useWindowMessages(){
    onMounted(function(){
        const msgs = window.MESSAGES ?? {};
        const typeMap = {
            success: "positive",
            error: "negative",
            warning: "warning",
            info: "info",
        }

        for(const mt of ["error", "warning", "success", "info"]){
            if(msgs[mt] && msgs[mt].length){
                for(const m of msgs[mt]){
                    Notify.create({
                        message: m,
                        type: typeMap[mt],
                    });
                }
            }
        }
        window.MESSAGES = {};
    })
}
