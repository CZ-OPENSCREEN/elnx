import settings from "./settingsDefault";
import imports from "./import";
let structure = null;
try{
    structure = require("@screenx/sxcm/config/structure").default;
}
catch(e){
    // nope
}

export default {
    ...settings,
    structure,
    imports,
}