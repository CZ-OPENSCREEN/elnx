<template>
    <q-form @submit.prevent="submit">
        <q-card>
            <q-card-section>
                <strong>Login</strong>
            </q-card-section>
            <q-card-section>
                <input type="hidden" name="csrfmiddlewaretoken" :value="csrf()">
                <q-input v-model="name" type="text" name="username" label="User name"></q-input>
                <q-input
                    v-model="pass"
                    error-message="Username or password is not correct"
                    :error="error === true"
                    type="password"
                    name="password"
                    label="Password"
                ></q-input>
            </q-card-section>
            <q-card-actions>
                <q-btn
                    v-bind="loginButton"
                    :loading="loading"
                >
                </q-btn>
            </q-card-actions>
        </q-card>
    </q-form>
</template>

<script>
    import axios from "axios";
    import {urls} from "/src/screenx/utils";

    // const urls = document.URLS;

    export default {
        data(){
            return {
                name: "",
                pass: "",
                loading: false,
                error: null,
            }
        },
        methods: {
            csrf(){
                return this.$q.cookies.get("csrftoken");
            },
            async submit(){
                this.loading = true;
                const res = await axios({
                    url: await urls("login"),
                    method: "post",
                    data: new FormData(this.$el),
                });
                this.loading = false;
                if(res.data.result){
                    this.error = false;
                    setTimeout(()=>{
                        if(window.location.search.startsWith("?next=")){
                            window.location = window.location.search.substr(6) + window.location.hash;
                        }
                        else{
                            window.location.reload();
                        }
                    }, 500);
                }
                else{
                    this.error = true;
                }
            }
        },
        computed: {
            loginButton(){
                if(this.error === false){
                    return {
                        icon: "fa fa-check",
                        type: "button",
                        color: "positive",
                        label: "Success",
                    }
                }
                else{
                    return {
                        icon: "fa fa-sign-in",
                        type: "submit",
                        color: "primary",
                        label: "Sign in",
                    }
                }
            }
        }

    }
</script>