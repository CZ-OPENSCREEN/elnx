<template>
   <div v-if="resetKey && resetError">
        <q-banner class="text-negative bg-red-1" rounded>
            <template v-slot:avatar>
                <q-icon name="sym_o_error" color="negative"/>
            </template>
            {{ resetError }}
        </q-banner>
        <div class="flex justify-end q-mt-xl q-pt-sm" style="border-top: dashed #d2d2d2 1px">
            <q-btn :href="resetUrl" label="Request a new link" icon="sym_o_mail" color="sx-dark-green"></q-btn>
        </div>
    </div>
    <form @submit.prevent="submit" ref="formEl" v-else>
        <template v-if="resetKey">
            <q-input
                type="username" label="Username" name="username" v-model="un"
                autocomplete="username" disable readonly class="q-mb-lg"
            />
            <q-input
                type="password" label="New password" name="password" v-model="np"
                :error="error !== null" :error-message="error" autocomplete="new-password"
            />
            <q-input type="password" label="Repeat new password" name="password_again" autocomplete="new-password" v-model="npa"/>
        </template>
        <q-input
            stack-label
            label="E-mail" name="email" v-model="email" v-else :error="error !== null" :error-message="error"
            hint="Enter an e-mail that is associated with the account fow which you want to reset the password"
        />
        <div class="flex justify-end q-mt-xl q-pt-sm" style="border-top: dashed #d2d2d2 1px">
            <q-btn type="submit" label="Reset" icon="sym_o_check" color="sx-dark-green"></q-btn>
        </div>
    </form>
</template>

<script>
    import {ref, toRefs} from "vue";
    import {Cookies, Notify} from "quasar";
    import axios from "axios";

    export default {
        props: ["resetKey", "username", "resetError", "resetUrl"],
        setup(props){
            const {resetKey, username} = toRefs(props);
            const formEl = ref(null);

            const error = ref(null);
            const email = ref(""), np = ref(""), npa = ref(""), un = ref(username);
            async function submit(){
                const fd = new FormData(formEl.value);
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                const res = await axios.post("", fd);
                if(res.data.status){
                    error.value = null;
                    if(resetKey.value){
                        Notify.create({
                            message: "Password was successfully reset. You can now log in.",
                            type: "positive",
                            progress: true,
                        });
                        setTimeout(async function(){
                            window.location = res.data.redirect;
                        }, 5000);
                        np.value = "";
                        npa.value = "";
                    }
                    else{
                        Notify.create({
                            message: "Password reset link was sent to your e-mail",
                            type: "positive",
                        });
                        email.value = "";
                    }
                }
                else{
                    error.value = res.data.error;
                }
            }

            return {
                formEl, submit, error, email, np, npa, un
            }
        }
    }
</script>
