<template>
	<div class="sx-container q-pa-lg">
        <div class="sx-top">
            <div class="sx-title">
                <img class="icon" :src="icon" alt="">
                {{object.name}}
            </div>
            <div class="sx-buttons">
                <slot name="actions"></slot>
            </div>
        </div>
        
        
        <div class="d-grid grid-md-col-3 grid-gap-1">
            <q-card class="q-pb-sm grid-md-col-span-2">
                <div id="main-table" class="sx-table">
                    <div class="sx-row">
                        <div class="sx-label">ID</div>
                        <div class="sx-value">
                            <div class="sx-id" v-if="object.type && object.id">ID<div class="sx-id-spacer"></div>{{object.type.prefix }}-{{object.id}}</div>
                        </div>
                    </div>
                    
                    <div class="sx-row">
                        <div class="sx-label">Description</div>
                        <div class="sx-value">{{object.description}}</div>
                    </div>
                    
                    <div class="sx-row">
                        <div class="sx-label">Type</div>
                        <div class="sx-value">{{object.type?.name}}</div>
                    </div>
                    
                    <div class="sx-row">
                        <div class="sx-label">Status</div>
                        <div class="sx-value">{{object.status?.name}}</div>
                    </div>
                    
                    <div class="sx-row">
                        <div class="sx-label">Financing model</div>
                        <div class="sx-value">{{object.financing_model?.name}}</div>
                    </div>
                    
                    <div class="sx-row">
                        <div class="sx-label">Funds</div>
                        <div class="sx-value">
                            <span v-for="(fund, index) in object.funds" :key="index">
                                <span v-if="index>0">,</span>
                                {{fund.code}}
                            </span>
                        </div>
                    </div>
                    
                    <div class="sx-row">
                        <div class="sx-label">External identifiers</div>
                        <div class="sx-value">
                            <span v-for="(eid, index) in object.external_ids" :key="index">
                                <q-badge color="secondary">{{eid.type}}</q-badge>
                                <a :href="eid.url" class="q-ml-sm">{{eid.eid}} <i class="far fa-external-link"></i></a>
                            </span>
                        </div>
                    </div>
                            
                    <div class="sx-row">
                        <div class="sx-label">Created</div>
                        <div class="sx-value">{{new Date(object.created).toLocaleString()}}</div>
                    </div>
                            
                    <div class="sx-row">
                        <div class="sx-label">Modified</div>
                        <div class="sx-value">{{new Date(object.modified).toLocaleString()}}</div>
                    </div>
                    
                    <div class="sx-row">
                        <div class="sx-label">Attachments</div>
                        <div class="sx-value">
                            <attachment-list :attachments="object.attachments"></attachment-list>
                        </div>
                    </div>
                </div>
            </q-card>
                
                
            <div>
                
                <div class="d-grid grid-gap-1">

                    <q-btn v-if="object.notebook" color="primary" padding="sm" type="link" class="full-width" square :href="object.notebook.url">
                        <div class="flex justify-between full-width q-pl-sm">
                            <div class="flex items-center grid-gap-05">
                                <i class="far fa-book fs-12 text-sx-green"></i>
                                Notebook
                                <span class="sx-count fs-08 fw-600 bg-sx-light-black lh-1 flex items-center grid-gap-025">
                                    {{ object.notebook.records }}
                                    <i class="fs-07 far fa-file-alt"></i>
                                    /
                                    {{ object.notebook.collections }}
                                    <i class="fs-07 far fa-copy"></i>
                                </span>
                            </div>
                            <i class="fas fa-chevron-right fs-15"></i>
                            <q-tooltip>Go to notebook</q-tooltip>
                        </div>
                    </q-btn>

                    <q-skeleton v-if="summary === null" type="rect" style="height: 90px;">
                    </q-skeleton>

                    <q-card class="bg-sx-black text-sx-white grid-gap-1 q-py-md q-px-lg" v-else-if="summary['all'].experiments > 0" style="border-color: var(--sx-dark-green)">
                        <div class="flex items-end justify-between">
                            <div class="fs-2 flex justify-center fw-600 items-center grid-gap-05">
                                <q-tooltip>Experiments</q-tooltip>
                                <img class="icon" :src="expIconLight" alt="" style="height: 1.75rem">
                                {{summary['all'].experiments}}
                            </div>
                            <div class="fw-600 fs-06 flex text-uppercase q-pb-sm" style="height: fit-content;">ALL ASSAYS</div>
                        </div>
                        <div class="q-pt-sm flex justify-center grid-gap-1" style="border-top: dashed #d2d2d2 1px;">
                            <div class="flex justify-center items-center grid-gap-05 fw-600">
                                <q-tooltip>Plates</q-tooltip>
                                <i class="text-sx-green fas fa-th"></i> {{summary['all'].plates.size}}
                            </div>
                            <div class="flex justify-center items-center grid-gap-05 fw-600">
                                <q-tooltip>Plate samples</q-tooltip>
                                <i class="text-sx-green fas fa-square"></i> {{summary['all'].wells}}
                            </div>
                            <div class="flex justify-center items-center grid-gap-05 fw-600">
                                <q-tooltip>Samples</q-tooltip>
                                <i class="text-sx-green fas fa-tint"></i> {{summary['all'].samples.size}}
                            </div>
                        </div>
                    </q-card>

                    <q-card class="q-pb-sm">
                        <div class="sx-table">
                            <div class="sx-row" v-for="(role, role_name) in roles" :key="role_name">
                                <div class="sx-label">{{capitalize(role_name) + 's'}}</div>
                                <div class="sx-value grid-gap-05">
                                    <span class="clickable" v-for="p in role" :key="p.id" style="cursor: pointer;">
                                        <i class="far fa-user"></i>
                                        {{p.user.fullname}}
                                      <q-popup-proxy>
                                        <q-banner>
                                          <span class="row">{{p.user.fullname}}</span>
                                          <span class="row" v-if="p.user.email">{{ p.user.email }}</span>
                                          <span class="row" v-if="p.user.phone_numbers"><template v-for="number in p.user.phone_numbers"><template v-if="index > 0">,</template>{{number}}</template></span>
                                          <span class="row">{{ p.organization.name }}</span>
                                        </q-banner>
                                      </q-popup-proxy>
                                    </span>
                                </div>
                            </div>
                        </div>
                    </q-card>
                </div>

            </div>
        </div>

        <!-- <div class="sx-object-section q-mt-lg">
            <div class="sx-object-title">
                <div class="left">
                    <i class="fas fa-tasks q-mr-sm"></i>
                    <div>Progress</div>
                </div>
            </div>

            <q-skeleton v-if="summary === null" type="rect" style="height: 90px;">
            </q-skeleton>
            
            <div v-else>
                <div id="stages" class="d-grid grid-gap-1 q-mt-lg" v-if="summary['all'].experiments > 0">
                    <template v-for="stage in stages" :key="stage">
                        <q-card class="grid-gap-05 q-py-md q-px-lg" v-if="summary[stage] !== undefined">
                            <div class="flex items-end justify-between">
                                <div class="fs-2 flex justify-center fw-600 items-center grid-gap-05">
                                    <q-tooltip>Experiments</q-tooltip>
                                    <img class="icon" :src="expIcon" alt="" style="height: 1.75rem">
                                    {{summary[stage].experiments}}
                                </div>
                                <div class="fw-600 fs-06 flex text-uppercase text-sx-black q-pb-sm" style="height: fit-content;">{{ stage }}</div>
                            </div>
                
                            <div class="q-pt-sm flex justify-center grid-gap-1" style="border-top: dashed #d2d2d2 1px;">
                                <div class="flex justify-center items-center grid-gap-05 fw-600">
                                    <q-tooltip>Plates</q-tooltip>
                                    <i class="fas fa-th"></i> {{summary[stage].plates.size}}
                                </div>
                                <div class="flex justify-center items-center grid-gap-05 fw-600">
                                    <q-tooltip>Plate samples</q-tooltip>
                                    <i class="fas fa-square"></i> {{summary[stage].wells}}
                                </div>
                                <div class="flex justify-center items-center grid-gap-05 fw-600">
                                    <q-tooltip>Samples</q-tooltip>
                                    <i class="fas fa-tint"></i> {{summary[stage].samples.size}}
                                </div>
                            </div>
                        </q-card>
                    </template>
                </div>
            </div>
        </div> -->

        <div class="sx-object-section q-mt-lg" v-if="summary && summary['all'].experiments > 0">
            <div class="sx-object-title">
                <div class="left">
                    <img class="icon" :src="expIcon" alt="">
                    <div>Experiments</div>
                </div>
            </div>

            <q-card class="q-pa-sm overflow-400">
                <project-tree :project="object" :cfg="cfg"></project-tree>
            </q-card>
        </div>


        <!-- <q-field :label="cfg.fields.attachments.label" stack-label>
            <template v-slot:control>
                <q-chip v-for="attachment in object.attachments" :key="attachment.id" removable @remove="$emit('dettached', attachment);">
                    <q-badge color="secondary">{{attachment.type}}</q-badge>
                    <a :href="urls.attachment.replace('0000', attachment.id)">{{attachment.filename}}</a>
                </q-chip>
            </template>
            <template v-slot:append>
                <add-attachment v-show="object.id" :options="['Invoice', 'Report', 'Others']" url="/api/attachments/" @attached="$emit('attached', $event);" />
            </template>
        </q-field> -->
	</div>
</template>

<style scoped>
    #stages{
        grid-template-columns: repeat(auto-fit, minmax(min(100%, 250px), 1fr));
    }

    #main-table .sx-row{
        grid-template-columns: 120px auto;
    }
</style>

<script>
import {ref, computed, toRefs} from 'vue';
import axios from "axios";
import {format} from 'quasar'
const {capitalize} = format

import ProjectTree from "./ProjectTree";

import AttachmentList from "@screenx/core/components/AttachmentList";
//import AddAttachment from "@screenx/core/components/add/AddAttachment";

const icon = require("/src/assets/img/icons/project_icon_dark.svg");
const expIcon = require("/src/assets/img/icons/experiment_icon_dark.svg");
const expIconLight = require("/src/assets/img/icons/experiment_icon.svg");

export default {
    // components: {AddAttachment, ProjectTree},
    components: {AttachmentList, ProjectTree},

    props: ["cfg", "object", "editUrl"],

    setup(props){
        const {object, cfg} = toRefs(props);
        const experiments = ref(null);
        const stages = ["assay development", "primary assay", "secondary assay", "confirmatory assay", "counter screening assay", "other"];

        axios.get(cfg.value.urls.getObjects, {
            params: {
                ids: object.value.pk,
                include: "experiments_summary",
            }
        }).then((res)=>{
            experiments.value = res.data.results[0].experiments_summary;
        });

        const summary = computed(() => {
            if(experiments.value !== null){
                const sum = {
                    "all": {
                        "experiments": 0,
                        "plates": new Set(),
                        "wells": 0,
                        "samples": new Set(),
                        "sources": new Set(),
                    }
                };
                for (const experiment of experiments.value) {
                    const stage = experiment.summary.stage;
                    if (!(stage in sum)) {
                        sum[stage] = 
                        {
                            "experiments": 0,
                            "plates": new Set(),
                            "wells": 0,
                            "samples": new Set(),
                            "sources": new Set(),
                        };
                    }
                    sum[stage].experiments += 1;
                    experiment.summary.plates.forEach(item => sum[stage].plates.add(item));
                    experiment.summary.samples.forEach(item => sum[stage].samples.add(item));
                    experiment.summary.sources.forEach(item => sum[stage].sources.add(item));
                    sum[stage].wells += experiment.summary.wells;

                    sum["all"].experiments += 1;
                    experiment.summary.plates.forEach(item => sum["all"].plates.add(item));
                    experiment.summary.samples.forEach(item => sum["all"].samples.add(item));
                    experiment.summary.sources.forEach(item => sum["all"].sources.add(item));
                    sum["all"].wells += experiment.summary.wells;
                }
                console.log(sum);
                return sum;
            }
            return null;

        });

        const roles = computed(() => {
            const roles = {"supervisor": [], "screener": [], "collaborator": []};
            for (const role of object.value.roles) {
                if (roles[role.role]) {
                    roles[role.role].push(role);
                } else {
                    roles[role.role] = [role];
                }
            }
            return roles;
        });

        const hrefEdit = ref(cfg.value.urls.edit.replace("0000", object.value.id));

        return {
            stages,
            summary,
            roles,
            hrefEdit,
            capitalize,
            icon, expIcon, expIconLight
        }
    },

}
</script>