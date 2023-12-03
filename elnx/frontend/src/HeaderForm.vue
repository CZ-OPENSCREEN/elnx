<template>
    <elnx-template>
        <template #page>
            <div class="flex justify-center">
                <q-card style="min-width: 400px;" class="q-mt-xl">
                    <q-card-section class="bg-primary text-white flex items-center">
                        <span class="text-bold q-ml-lg">Login (use IMG credentials)</span>
                    </q-card-section>
                    <q-card-section>
                        <!-- <component :is="comp" v-bind="$attrs" /> -->
                        <login-form :reset='false'></login-form>
                    </q-card-section>
                </q-card>
            </div>
        </template>
    </elnx-template>
</template>

<script>
    import ElnxTemplate from "./ElnxTemplate";
    import LoginForm from "@screenx/core/components/LoginForm";

    export default {
        components: {ElnxTemplate, LoginForm}
    }
    
</script>