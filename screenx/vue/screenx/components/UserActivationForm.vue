<template>
    <form action="" v-if="status" @submit.prevent="submit" ref="formEl" novalidate>
        <q-input v-bind="fields.email" readonly></q-input>
        <q-input v-bind="fields.username"></q-input>
        <q-input type="password" v-bind="fields.password1" bottom-slots>
            <template #hint>
                <div v-html="p1hint"></div>
            </template>
        </q-input>
        <q-input style="margin-top: 50px;" type="password" v-bind="fields.password2"></q-input>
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

    import {urls} from "@screenx/core/utils";

    export default {
        props: ["status", "message", "form"],
        setup(props){
            const {status, form: activateForm} = toRefs(props);
            if(status.value){
                const {data, errors, fieldsCfg, getErrors} = form(activateForm);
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

                const formEl = ref(null);

                return {
                    p1hint, formEl, submit, fields,
                }
            }
        }
    }
</script>