import {QuasarFormConfig} from "@maddogcz/djangoforms/lib/composables/cfgQuasar.js";
import {date} from "quasar";
// import DateFormat from "date-format";


function modelAutocomplete(field, res){
    res.model = field.model;
    res.url = field.modelAutocomplete;
    res.multiple = field.multiple;
    if(field.multiple){
        res.useChips = true;
    }
    else {
        res.optionsExtend = [{
            value: "",
            label: "---------",
        }]
    }
}

class ScreenxFormConfig extends QuasarFormConfig{

    nativeAttrs = ["required", "readonly", "min", "max", "step", "placeholder"]

    fieldCfg(fname, ...args){
        const res = super.fieldCfg(fname, ...args);
        const field = this.getField(fname);
        if(field.required){
            res["class"] = ["field-required"];
        }
        if(field.widget == "TagWidget"){
            res["model"] = this.form.value.model;
        }
        if(field.widget == "ModelAutocomplete"){
            modelAutocomplete(field, res);
        }
        else if(field.widget == "PlateProductSelect"){
            modelAutocomplete(field, res);
            res.plateproductApi = field.plateproductApi;
            res.searchForm = field.searchForm;
        }
        else if(field.widget == "SelectMultiple"){
            res["useChips"] = true;
            res["optionsSelectedClass"] = "text-accent";
        }

        else if(field.widget == "OntologySelect"){
            res.ontology = field.ontology;
            res.maxValues = field.maxValues;
            if(!res.placeholder){
                res.placeholder = field.placeholder || `Search for ${field.label}`;
            }
            res.subset = field.subset;
            res.ontologyLabel = field.ontologyLabel;
            // res.defaultValues = field.defaultValues;
            res.service = field.service;
        }

        else if(field.widget == "ProteinSelect"){
            res.url = field.url;
        }

        else if(field.widget == "StructureInput"){
            res.url = field.url;
            res.form = field.form;
            res.synonymForm = field.synonymForm;
            // res.existing = field.existing;
        }
        return res;
    }

    getData(data){
        const res = super.getData(data);
        for(const k of Object.keys(res)){
            const field = this.getField(k);
            const v = res[k];
            if(field){
                if(field.widget == "DateTimeInput" && v){
                    // res[k] = DateFormat.asString("yyyy-MM-dd hh:mm", new Date(v))
                    res[k] = date.formatDate(new Date(v), "YYYY-MM-DD HH:mm");
                }
                else if(field.widget == "TagWidget"){
                    if(!res[k]){
                        res[k] = [];
                    }
                }
            }

        }

        return res;
    }


    fieldType(fname){
        const widget = this.getField(fname).widget;
        if(widget == 'CheckboxInput'){
            return "q-toggle";
        }
        return super.fieldType(fname);
    }
}


export default {
    formCfg: ScreenxFormConfig,
}
