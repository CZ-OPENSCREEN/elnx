<template>
    <form action="" v-if="status" @submit.prevent="submit" ref="formEl" novalidate>
        <q-input v-bind="fieldCfg('username')"></q-input>
        <q-input type="password" v-bind="p1Cfg()" bottom-slots>
            <template #hint>
                <div v-html="p1hint"></div>
            </template>
        </q-input>
        <q-input style="margin-top: 50px;" type="password" v-bind="fieldCfg('password2')"></q-input>
        <q-btn type="submit" label="Submit" color="accent" class="q-mt-lg"></q-btn>
    </form>
    <div v-else class="q-pa-md">
        <q-banner class="bg-negative text-white">
            <template #avatar>
                <q-icon name="fa fa-exclamation-triangle"></q-icon>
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

    import {urls} from "/src/screenx/utils";

    export default {
        props: ["status", "message", "form"],
        setup(props){
            const {status, form: activateForm} = toRefs(props);
            if(status.value){
                const {data, errors, fieldCfg, getErrors} = form(activateForm);
                const p1hint = ref("");
                function p1Cfg(){
                    const ret = fieldCfg("password1");
                    p1hint.value = ret.hint;
                    delete ret["hint"];
                    return ret;
                }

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

                const formEl = ref(null);

                return {
                    fieldCfg, p1Cfg, p1hint, formEl, submit
                }
            }
        }
    }
</script>