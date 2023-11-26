<template>
    <form @submit.prevent="submit" ref="formEl">
        <template v-if="resetKey">
            <q-input
                stack-label
                type="password" label="New password" name="password" v-model="np"
                :error="error !== null" :error-message="error"
            />
            <q-input type="password" label="Repeat new password" name="password_again" v-model="npa"/>
        </template>
        <q-input
            stack-label
            label="E-mail" name="email" v-model="email" v-else :error="error !== null" :error-message="error"
            hint="Enter an e-mail that is associated with the account fow which you want to reset the password"
        />
        <div class="flex justify-end q-mt-xl q-pt-sm" style="border-top: dashed #d2d2d2 1px">
            <q-btn type="submit" label="Reset" icon="fas fa-check" color="sx-dark-green"></q-btn>
        </div>
    </form>
</template>

<script>
    import {ref, toRefs} from "vue";
    import {Cookies, Notify} from "quasar";
    import axios from "axios";

    export default {
        props: ["resetKey"],
        setup(props){
            const {resetKey} = toRefs(props);
            const formEl = ref(null);

            const error = ref(null);
            const email = ref(""), np = ref(""), npa = ref("");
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
                formEl, submit, error, email, np, npa
            }
        }
    }
</script>