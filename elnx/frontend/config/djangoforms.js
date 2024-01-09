import formCfg from "@screenx/core/config/djangoforms";

export default formCfg;
// import {QuasarFormConfig} from "@maddogcz/djangoforms/lib/composables/cfg";
// // import DateFormat from "date-format";
// import {date} from "quasar";


// function modelAutocomplete(field, res){
//     res.model = field.model;
//     res.url = field.modelAutocomplete;
//     res.multiple = field.multiple;
//     if(field.multiple){
//         res.useChips = true;
//     }
//     else {
//         res.optionsExtend = [{
//             value: "",
//             label: "---------",
//         }]
//     }
// }

// class ScreenxFormConfig extends QuasarFormConfig{

//     nativeAttrs = ["required", "readonly", "min", "max", "step", "placeholder"]
    
//     fieldCfg(fname){
//         const res = super.fieldCfg(fname);
//         const field = this.getField(fname);
//         if(field.required){
//             res["class"] = ["field-required"];
//         }
//         if(field.widget == "ModelAutocomplete"){
//             modelAutocomplete(field, res);
//         }
//         return res;
//     }

//     getData(data){
//         const res = super.getData(data);
//         for(const k of Object.keys(res)){
//             const field = this.getField(k);
//             const v = res[k];
//             if(field){
//                 if(field.widget == "DateTimeInput" && v){
//                     // res[k] = DateFormat.asString("yyyy-MM-dd hh:mm", new Date(v))
//                     res[k] = date.formatDate(new Date(v), "YYYY-MM-DD HH:mm")
//                 }
//             }

//         }

//         return res;
//     }


//     fieldType(fname){
//         const widget = this.getField(fname).widget;
//         if(widget == 'CheckboxInput'){
//             return "q-toggle";
//         }
//         return super.fieldType(fname);
//     }
// }


// export default {
//     formCfg: ScreenxFormConfig,
// }