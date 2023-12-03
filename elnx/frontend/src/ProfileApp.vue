<template>
    <elnx-template>
        <template #page>
            <div class="flex justify-center">
                <q-card style="min-width: 800px;" class="q-mt-xl">
                    <q-card-section>
                        <profile-form v-bind="$attrs"></profile-form>
                    </q-card-section>
                </q-card>
            </div>
        </template>
    </elnx-template>
</template>

<script>
    import ElnxTemplate from "./ElnxTemplate";
    import ProfileForm from "@screenx/core/components/forms/ProfileForm";

    export default {
        components: {ElnxTemplate, ProfileForm}
    }
</script>