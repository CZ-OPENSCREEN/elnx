import {ref} from 'vue';

export function numericModeOptions(def="exact"){
    const options = [
        {
            label: "<",
            value: "lt",
        },
        {
            label: "<=",
            value: "lte",
        },
        {
            label: "=",
            value: "exact",
        },
        {
            label: ">=",
            value: "gte",
        },
        {
            label: ">",
            value: "gt",
        },
        {
            label: "Range",
            value: "range",
        }
    ];

    const def_opt = options.filter((o)=>o.value == def)[0];

    return {
        options: ref(options),
        mode: ref(def_opt),
    }
}
