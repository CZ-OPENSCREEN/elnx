<template>
    <elnx-template>
        <template #page>
            <div class="flex justify-center">
                <q-card style="width: clamp(350px, 400px, 95vw)" class="q-mt-xl">
                    <q-card-section class="bg-primary text-white flex grid-gap-1">
                        <i class="fas fa-user fs-12 text-sx-green"></i>
                        <span class="text-bold">
                            Login (use IMG credentials)</span>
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