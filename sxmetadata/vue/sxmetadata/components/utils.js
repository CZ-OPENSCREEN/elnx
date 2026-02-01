const uuid_re = /[a-z0-9]{8}(?:-[a-z0-9]{4}){3}-[a-z0-9]{12}/g;

export function extractUUIDs(text){
    const res = new Set();
    for(const [uuid] of text.matchAll(uuid_re)){
        res.add(uuid);
    }
    return res;
}


export function templateMetadataCombine(template, metadata=null){
    let k = 0;
    const res = structuredClone(template).data;
    for(const r of res){
        r._meta = {
            inTemplate: true,
            key: k++,
        }
    }

    for (const d of metadata || []) {
        let found = false
        for (const oldD of res.data) {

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
            d._meta = {
                inTemplate: false,
                key: k++,
            }
            res.data.push(d);
        }
    }
    return res;
}


export const metadataValueTypes = [
    "String", "Integer", "Float", "Boolean", "Date", "Select", "Ontology", "Link", // "SXObject"
]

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