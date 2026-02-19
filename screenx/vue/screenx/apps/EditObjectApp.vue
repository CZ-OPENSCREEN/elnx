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
            <div class="bg-white q-px-md" :style="{width: width}">
                <template v-if="title !== false">
                    <div class="text-h3" v-if="objectId">Edit {{objectLabel}}</div>
                    <div class="text-h3" v-else>Create new {{modelName}}</div>
                </template>
                <component
                    :is="EditComponent"
                    v-bind="$attrs"
                    :cfg="bcfg"
                    :object-id="objectId"
                    @success="redirect"
                ></component>
            </div>
        </template>
    </screenx-template>
</template>

<script>
    // import ScreenxTemplate from "/src/ScreenxTemplate.vue";
    // import EditObject from "@screenx/core/components/forms/EditObject.vue";
    import {getInstance as getBrowse} from "../config/browse.js";

    export default {
        // components: {
        //     ScreenxTemplate,
        //     // EditObject
        // },
        props: {
            objectId: Number,
            modelName: String,
            objectLabel: String,
            editForm: Object,
            templateComponent: Boolean,
            title: Boolean,
            width: {
                type: String,
                default: "800px",
            }
        },
        methods: {
            redirect(url){
                window.location = url;
            }
        },
        setup(props, {attrs}){
            const bcfg = getBrowse(attrs);
            const EditComponent = bcfg.getComponent('edit');
            return {EditComponent, bcfg};
        }
    }
</script>
