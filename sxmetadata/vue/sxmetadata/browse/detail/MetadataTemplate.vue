<template>
	<div class="sx-container q-pa-lg">
        <div class="sx-top">
            <div class="sx-title">
                <q-icon name="far fa-clipboard-list" class="icon" />
                {{object.name}}
            </div>
            <div class="sx-buttons">
                <slot name="actions"></slot>
            </div>
        </div>

        <div class="d-grid grid-md-col-3 grid-gap-15">
            <div class="grid-md-col-span-2">
                <q-card class="q-pb-sm">
                    <div id="main-table" class="sx-table">                    
                        <div class="sx-row">
                            <div class="sx-label">Name</div>
                            <div class="sx-value"><div class="sx-badge bg-sx-dark-green">{{object.name}}</div></div>
                        </div>

                        <div class="sx-row">
                            <div class="sx-label">ID</div>
                            <div class="sx-value">
                                <div class="sx-id">ID<div class="sx-id-spacer"></div>{{object.id}}</div>
                            </div>
                        </div>

                        <template v-for="f in templateFields" :key="f">
                            <div class="sx-row" v-if="object[f] !== undefined && object[f] !== null">
                                <div class="sx-label">{{labels[f]}}</div>
                                <div class="sx-value">
                                    {{typeof object[f] === 'object' ? object[f]._label : object[f]}}
                                </div>
                            </div>
                        </template>

                        <template v-for="f in dateFields" :key="f">
                            <div class="sx-row" v-if="object[f]">
                                <div class="sx-label">{{labels[f]}}</div>
                                <div class="sx-value">{{new Date(object[f]).toLocaleString()}}</div>
                            </div>
                        </template>                            
                    </div>
                </q-card>
            </div>           
            <div class="sx-object-section" style="align-self: end;">
                <div class="sx-object-title">
                    <div class="left">
                        <i class="far fa-tag q-mr-sm"></i>
                        <div>Tags</div>
                    </div>
                    <div class="sx-count">{{object.tags.length}}</div>
                </div>
                <q-card>
                    <div class="q-pa-md flex grid-gap-025" v-if="object.tags.length">
                        <q-chip v-for="tag in object.tags" :key="tag" color="primary" text-color="white" dense class="q-ma-none q-pa-sm fs-08" size="sm">
                            <i class="fas fa-tag q-mr-xs fs-07"></i>
                            {{tag}}
                        </q-chip>
                    </div>

                    <div class="q-pa-md fs-09" v-else>
                        <i class="fas fa-info-circle q-mr-xs"></i> No tags assigned
                    </div>
                </q-card>
            </div>         
        </div>
        <div class="sx-object-section q-pt-lg">
            <div class="sx-object-title q-mb-xs">
                <div class="left items-start">
                    <q-icon name="far fa-list-alt" />
                    <div>Metadata Fields</div>
                </div>
            </div>
            <metadata-block :metadata="object" :show-title="false"></metadata-block>
        </div>
    </div>
</template>

<style scoped>

    #main-table .sx-row{
        grid-template-columns: 140px auto;
    }

</style>

<script>
import {toRefs} from 'vue';
import MetadataBlock from "@screenx/sxmetadata/components/MetadataBlock.vue";

export default {
    components: {MetadataBlock},

    props: ["cfg", "object", "editUrl", "labels"],

    setup(props){
        const {object, cfg} = toRefs(props);
        const templateFields = ["objecttype", "user", "public", "mandatory"]
        const dateFields = ["created", "modified"]

        return {
            templateFields, dateFields
        }
    },

}
</script>