<template>
    <elnx-template :page-classes="['row', 'justify-center', 'bg-grey-2']">
        <template #page>
            <div class="bg-white q-px-md">
                <!-- <div class="text-h3" v-if="objectId">Edit {{objectLabel}}</div>
                <div class="text-h3" v-else>Create new {{modelName}}</div> -->
                <component
                    :is="EditComponent"
                    v-bind="$attrs"
                    :object-id="objectId"
                    @success="redirect('/')"
                    @cancel="redirect('/')"
                ></component>
            </div>
        </template>
    </elnx-template>
</template>

<script>
    import ElnxTemplate from "/src/ElnxTemplate";
    import browseCfg from "/config/browse";

    export default {
        components: {
            ElnxTemplate
        },
        props: ["objectId", "modelName", "objectLabel"],
        methods: {
            redirect(url){
                window.location = url;
            }
        },
        setup(props, {attrs}){
            const bcfg = new browseCfg(attrs);
            const EditComponent = bcfg.getComponent('edit');
            return {EditComponent};
        }
    }
</script>
