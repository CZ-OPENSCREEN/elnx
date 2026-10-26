import {extend} from "quasar";


const uuid_re = /[a-z0-9]{8}(?:-[a-z0-9]{4}){3}-[a-z0-9]{12}/g;

export function extractUUIDs(text){
    const res = new Set();
    for(const [uuid] of text.matchAll(uuid_re)){
        res.add(uuid);
    }
    return res;
}


export const metadataValueTypes = [
    "String", "Integer", "Float", "Boolean", "Date", "Select", "Ontology", "Link", // "SXObject"
]

export const metaBase = {
    type: metadataValueTypes[0],
    name: {
        value: "",
        ontology: false,
        ontologies: [],
    },
    value: {
        value: "",
        required: false,
        min: null,
        max: null,
        single: true,
        ontologies: [],
        options: [""]
    },
    unit: {
        value: null,
        ontology: false,
    }
}

export function templateMetadataCombine(template, metadata=null){
    let k = 0;
    let res
    if(template){
        res = structuredClone(template).data;
        for(const r of res){
            r._meta = {
                inTemplate: true,
                key: k++,
            }
        }
    }
    else{
        res = [];
    }

    for (const d of (metadata || [])) {
        let found = false
        for (const oldD of res) {

            if (oldD.name.ontology && d.name.ontology) {
                if ((oldD.name.value[0].label == d.name.value[0].label) &&
                    (oldD.name.value[0].ontology == d.name.value[0].ontology)) {
                        oldD.value = d.value;
                        found = true;
                    }
            }
            else if ((oldD.name.value == d.name.value) &&
                     (oldD.type == d.type)) {
                oldD.value = d.value;
                found = true;
            }
        }
        if (!found) {
            res.push({
                ...d,
                _meta: {
                    inTemplate: false,
                    key: k++,
                }
            })
        }
        // else{
        //     res.push(extend(true, {}, metaBase, oldD);
        // }
    }
    const fres = [];
    for(const d of res){
        fres.push(extend(true, {}, metaBase, d));
    }
    
    return fres;
}

export const typeDescriptions = {
    "String": "Free text input",
    "Integer": "Whole number",
    "Float": "Decimal number",
    "Boolean": "True/False value",
    "Date": "Date and time",
    "Select": "Choose from predefined options",
    "Ontology": "Select from ontology terms",
    "Link": "URL or hyperlink",
    //"SXObject": "Reference to another object"
};

export function exportMetadata(md){
    // Minimize data for database
    const res = [];
    for(const m of md){
        const cp = structuredClone(m);
        delete cp._meta;
        if(!cp.name.ontology){
            delete cp.name.ontologies;
        }
        if(cp.type != "Ontology"){
            delete cp.value.ontologies;
            delete cp.value.single;
        }
        if(!["Integer", "Float"].includes(cp.type)){
            delete cp.value.min;
            delete cp.value.max;
            delete cp.unit;
        }
        if(cp.type != "Select"){
            delete cp.value.options;
        }
        res.push(cp);
    }
    return res
}
