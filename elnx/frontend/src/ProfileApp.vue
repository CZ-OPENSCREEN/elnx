<template>
    <elnx-template>
        <template #page>
            <div class="sx-container q-pt-lg q-pa-md">
                <div class="sx-title fs-12 q-pb-xs">
                    <i class="far fa-user q-mr-sm"></i>
                    User profile
                </div>
                <q-card style="full-width">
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