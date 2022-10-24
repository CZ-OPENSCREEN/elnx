import { ref, nextTick } from 'vue';
import axios from "axios";


export default function useLazyLoading(modelValue, url){
    const initialized = ref(false);
    const internalUrl = ref(url);
    const loading = ref(false);
    const selected = ref(null);
    const options = ref([]);
    
    if (modelValue) {
        selected.value = {value: modelValue.id, label: modelValue._label};
    }

    const abortFilterFn = () => {
        //console.log('delayed filter aborted')
    };

    async function downloadOptions(){
        try {
            let method = axios.get;
            const res = await method(
                internalUrl.value,
                {},
                {},
            );
            internalUrl.value = res.data.next;
            Object.keys(res.data.results).forEach(function(key) {
                let obj = res.data.results[key];
                options.value.push({value: obj.id, label: obj._label, ...obj});
            });
        } catch (error) {
            console.log(error.response);
        }
    }

    async function filterFn(val, update){
        if (!initialized.value && !loading.value) {
            loading.value = true;
            await downloadOptions();
            initialized.value = true;
            loading.value = false;
        }
        update();    
    }



    async function onScroll ({to, ref, from, index, direction}) {
        //console.log("onScroll");
        //console.log(from, to, index, direction);
        const lastIndex = options.value.length - 1

        if (loading.value !== true && index === lastIndex && internalUrl.value !==null) {
            loading.value = true;
            await downloadOptions();
            loading.value = false;
            nextTick(() => {
              ref.refresh()
            })
        }
    }

    const clearSelection = (toDefault=true) => {
        if (toDefault) {
            selected.value = modelValue;
        } else {
            selected.value = null;
        }
    };

    return {initialized,
            loading,
            selected,
            options,
            internalUrl,
            abortFilterFn,
            downloadOptions,
            filterFn,
            onScroll,
            clearSelection
    }
}