<template>
    <screenx-template>
        <template #page>
            <edit-template
                @submitted="submitted"
                v-bind="$attrs"
            />
        </template>
    </screenx-template>
</template>

<script>
    import EditTemplate from "./EditTemplate.vue";

    export default {
        components: {
            // ScreenxTemplate,
            EditTemplate,
        },
        methods: {
            submitted(res){
                window.location = res.url;
            }
        },
    }
</script>