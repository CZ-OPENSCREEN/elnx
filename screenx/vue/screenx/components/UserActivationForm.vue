<template>
    <form action="" v-if="status" @submit.prevent="submit" ref="formEl" novalidate>
        <q-input v-bind="fields.email" readonly></q-input>
        <q-input class="q-mt-sm" v-bind="fields.username" autocomplete="username"></q-input>
        <q-input class="q-mt-lg" type="password" v-bind="fields.password1" autocomplete="new-password" bottom-slots>
            <template #hint>
                <div v-html="p1hint"></div>
            </template>
        </q-input>
        <q-input style="margin-top: 100px;" type="password" v-bind="fields.password2" autocomplete="new-password"></q-input>

        <div style="border-top: dashed #d2d2d2 1px; margin-top: 2rem" class="q-pt-sm">
            <q-btn type="submit" label="Submit" color="accent"></q-btn>
        </div>
    </form>
    <div v-else class="q-pa-md">
        <q-banner class="bg-negative text-white">
            <template #avatar>
                <q-icon name="sym_o_warning"></q-icon>
            </template>
            {{message}}
        </q-banner>
    </div>
</template>

<script>
    import {toRefs, ref} from "vue";
    import {Cookies, Notify} from "quasar";
    import axios from "axios";
    import {form} from "@maddogcz/djangoforms";

    import {urls} from "../utils.js";

    export default {
        props: ["status", "message", "form"],
        setup(props){
            const {form: activateForm} = toRefs(props);
            const formEl = ref(null);
            const {errors, fieldsCfg, getErrors} = form(activateForm);
            const fields = fieldsCfg();
            const p1hint = fields.password1.hint;
            delete fields.password1.hint;
            async function submit(){
                const fd = new FormData(formEl.value);
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                const res = (await axios.post("", fd)).data;
                if(!res.status){
                    if(res.form){
                        errors.value = getErrors(res.form.errors);
                    }
                    if(res.message){
                        Notify.create({
                            message: res.message,
                            type: "negative",
                        })
                    }
                }
                else{
                    window.location = await urls("profile");
                }
            }
            return {
                p1hint, formEl, submit, fields,
            }
        }
    }
</script>
