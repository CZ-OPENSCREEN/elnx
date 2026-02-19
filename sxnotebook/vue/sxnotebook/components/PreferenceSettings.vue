<template>
    <q-list v-if="data">
        <q-item-label header>User settings</q-item-label>
        <q-item>
            <q-item-section>
                <q-item-label>Paste text</q-item-label>
            </q-item-section>
            <q-item-section side>
                <q-option-group
                  v-model="data.paste"
                  :options="pasteOpt"
                  color="primary"
                  inline
                />
            </q-item-section>
        </q-item>
    </q-list>
</template>

<script>
    import {ref} from "vue";
    // import {Cookies, Notify} from "quasar";
    // import axios from "axios";

    // import {urls} from "@screenx/core/utils.js";

    import {getSettings, saveSettings} from "./utils";

    export default {
        setup(props){
            const data = ref(null);
            getSettings().then(s=>data.value=s)

            const pasteOpt = ref([
                {label: "HTML", value: "html"},
                {label: "HTML without styles", value: "html-nostyle"},
                {label: "always ask", value: "ask"},
            ]);

            async function save(){
                return saveSettings(data.value);
                // const fd = new FormData();
                // fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                // fd.set("key", "notebook.settings");
                // fd.set("settings", JSON.stringify(data.value));
                // await axios.post(await urls("settings"), fd);
                // Notify.create({
                //     type: "positive",
                //     message: "User settings saved",
                // })
            }

            return {
                data, pasteOpt, save
            }
        }
    }
</script>