<template>
    <div class="cursor-pointer">
        <q-icon name="fas fa-plus" @click="prompt = true; cleanObject();"></q-icon>
        <q-dialog v-model="prompt">
            <q-card style="min-width: 350px">
                <q-card-section>
                  <div class="text-h6">Add {{label}}</div>
                </q-card-section>

                <q-card-section class="q-pt-none">
                    <lazy-select :url="url" :modelValue="user" @update:modelValue="user_selected($event); prompt= false" />
                </q-card-section>
            </q-card>
        </q-dialog>
    </div>
</template>

<script type="text/javascript">
import { ref } from 'vue';
import axios from "axios";
import LazySelect from "@screenx/core/components/LazySelect";

export default {

    emits: ['newItem'],
    components: {LazySelect},
    props: {
        label: {
            type: String,
            default: "user",
        },
        url: {
            type: String,
            default: "/api/users/",
        },
    },

    data() {
        return {
            users: {},
            prompt: ref(false),
        }
    },

    methods: {
        user_selected(event) {
            this.$emit('newItem', event);
        },

        cleanObject() {
            this.user = null;
        },

    }


}
</script>