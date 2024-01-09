<template>
    <component
        :is="EditComponent"
        v-bind="$attrs"
        :object-id="objectId"
        @success="redirect"
        v-if="templateComponent"
    ></component>
    <screenx-template :page-classes="['row', 'justify-center', 'bg-grey-2']" v-else>
        <template #page>
            <div class="bg-white q-px-md" style="width: 800px">
                <div class="text-h3" v-if="objectId">Edit {{objectLabel}}</div>
                <div class="text-h3" v-else>Create new {{modelName}}</div>
                <component
                    :is="EditComponent"
                    v-bind="$attrs"
                    :object-id="objectId"
                    @success="redirect"
                ></component>
            </div>
        </template>
    </screenx-template>
</template>

<script>
    // import ScreenxTemplate from "/src/ScreenxTemplate";
    // import EditObject from "@screenx/core/components/forms/EditObject";
    import {getInstance as getBrowse} from "../config/browse";

    export default {
        // components: {
        //     ScreenxTemplate,
        //     // EditObject
        // },
        props: ["objectId", "modelName", "objectLabel", "editForm", "templateComponent"],
        methods: {
            redirect(url){
                window.location = url;
            }
        },
        setup(props, {attrs}){
            const bcfg = getBrowse(attrs);
            const EditComponent = bcfg.getComponent('edit');
            return {EditComponent};
        }
    }
</script>
