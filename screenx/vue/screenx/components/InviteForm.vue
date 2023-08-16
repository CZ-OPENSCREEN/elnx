<template>
    <form ref="formEl" @submit.prevent="submit">
        <q-input
            label="E-mail" v-model="email" type="textarea" placeholder="Enter e-mail address(es)"
            :error-message="error" :error="error !== null" name="email"
        ></q-input>
        <q-btn type="submit" label="Invite users" color="accent" class="q-mt-lg"></q-btn>
    </form>
</template>

<script>
    import {ref} from "vue";
    import {Cookies, Notify} from "quasar";
    import axios from "axios";

    import {urls} from "@screenx/core/utils";

    export default {
        setup(props){
            const email = ref("");
            const error = ref(null);
            const formEl = ref(null);

            async function submit(){
                const fd = new FormData(formEl.value);
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                const res = (await axios.post(await urls("invite"), fd)).data;
                if(res.status){
                    email.value = "";
                    Notify.create({
                        message: `${res.count} invitation E-mail(s) sent`,
                        type: "positive",
                    });
                    error.value = null;
                }
                else{
                    if(res.message){
                        Notify.create({
                            message: res.message,
                            type: "negative",
                            html: true,
                        });
                        return;
                    }
                    const errors = res.errors;
                    for(const k of Object.keys(errors)){
                        const errs = errors[k];
                        if(k == "email"){
                            error.value = errs.join("; ");
                        }
                        else{
                            Notify.create({
                                message: `${k}: ${errs.join("; ")}`,
                                type: "negative",
                            });
                        }
                    }
                }
            }

            return {
                email, submit, error, formEl
            }
        }
    }
</script>