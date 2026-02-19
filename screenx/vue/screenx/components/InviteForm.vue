<template>
    <form ref="formEl" @submit.prevent="submit">
        <q-input
            label="E-mails" v-model="email" type="textarea" placeholder="Enter e-mail address(es)"
            :error-message="error" :error="error !== null" name="email"
        ></q-input>
        <div class="q-gutter-y-md q-mt-md">
            <model-autocomplete
                multiple use-chips label="User group" model="screenx.UserGroup"
                name="usergroup" v-model="userGroup"
            />
            <model-autocomplete
                multiple use-chips label="Group" model="auth.Group"
                name="group" v-model="group"
            />
        </div>
        <q-btn type="submit" label="Invite users" color="accent" class="q-mt-lg"></q-btn>
    </form>
</template>

<script>
    import {ref} from "vue";
    import {escapeHtml} from "@vue/shared"
    import {Cookies, Notify} from "quasar";
    import axios from "axios";

    import {urls} from "@screenx/core/utils.js";
    import ModelAutocomplete from "@screenx/core/components/forms/ModelAutocomplete.vue";

    export default {
        components: {ModelAutocomplete},
        setup(){
            const email = ref("");
            const error = ref(null);
            const formEl = ref(null);
            const userGroup = ref([]);
            const group = ref([]);

            async function submit(){
                const fd = new FormData(formEl.value);
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                const res = (await axios.post(await urls("invite"), fd)).data;
                if(res.status){
                    email.value = "";
                    userGroup.value = [];
                    group.value = [];
                    Notify.create({
                        message: `${res.count} invitation E-mail(s) sent`,
                        type: "positive",
                    });
                    error.value = null;
                }
                else{
                    if(res.messages){
                        Notify.create({
                            message: res.messages.map(escapeHtml).join("<br>"),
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
                email, submit, error, formEl, userGroup, group
            }
        }
    }
</script>
