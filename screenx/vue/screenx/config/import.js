import {defineAsyncComponent} from "vue";

export default class Import{
    imports = {
        // "Samples": import("@screenx/sxcm/imports/Samples"),
        // "SampleSolids": import("@screenx/sxcm/imports/SampleSolids"),
        // "Racks": import("@screenx/sxcm/imports/Racks"),
        // "Endpoints": import("@screenx/sxassay/imports/Endpoints"),
        // "EchoLogs": import("@screenx/sxassay/imports/EchoLogs"),
        // "QCs": import("@screenx/sxqc/imports/QCs"),
        // "Activity": import("@screenx/sxactivity/imports/Activity"),
    }

    getImports(){
        const ret = []
        for(const k of Object.keys(this.imports)){
            ret[k] = defineAsyncComponent({
                loader: ()=>this.imports[k],
            });
        }
        return ret;
    }

    getImport(name){
        return defineAsyncComponent({
            loader: ()=>this.imports[name],
        });
    }
}