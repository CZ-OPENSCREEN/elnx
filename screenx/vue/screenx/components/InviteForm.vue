<template>
    <form ref="formEl" @submit.prevent="submit">
        <q-input
            label="E-mail" v-model="email"
            :error-message="error" :error="error !== null" name="email"
        ></q-input>
        <q-btn type="submit" label="Invite user" color="accent" class="q-mt-lg"></q-btn>
    </form>
</template>

<script>
    import {ref} from "vue";
    import {Cookies, Notify} from "quasar";
    import axios from "axios";

    import ProxidrugsTemplate from "/src/ProxidrugsTemplate";
    import {urls} from "/src/screenx/utils";

    export default {
        components: {
            ProxidrugsTemplate,
        },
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
                        message: "Invitation E-mail sent",
                        type: "positive",
                    });
                    error.value = null;
                }
                else{
                    if(res.message){
                        Notify.create({
                            message: res.message,
                            type: "negative",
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