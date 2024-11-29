<template>
	<div class="sx-container q-pa-lg">
        <div class="sx-top">
            <div class="sx-title">
                <img class="icon" :src="icon" alt="">
                {{object.short_name || object.name}}
            </div>
            <div class="sx-buttons">
                <event-subscribe :default-value="subscribeDefault" model="Project" :pk="object.pk"></event-subscribe>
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
                
                        <div class="sx-row">
                            <div class="sx-label">Short name</div>
                            <div class="sx-value">{{ object.short_name || '-' }}</div>
                        </div>
                
                        <div class="sx-row" v-if="object.access">
                            <div class="sx-label">Access type</div>
                            <div class="sx-value">
                                {{ object.access }}
                            </div>
                        </div>

                         <div class="sx-row" v-if="object.project_parent">
                            <div class="sx-label">Parent project</div>
                            <div class="sx-value">
                                <a :href="projectHref(object.project_parent.id)">{{object.project_parent.id}}: {{object.project_parent.name}}</a>
                            </div>
                        </div>

                        <div class="sx-row" v-if="object.children">
                            <div class="sx-label">Sub-projects</div>
                            <div class="sx-value">
                                <div>
                                    <div v-for="ch in object.children">
                                        <a :href="projectHref(ch.pk)">{{ch.pk}}: {{ch.name}}</a>
                                    </div>
                                </div>
                            </div>
                        </div>
                        
                        <template v-for="f in projectFields">
                            <div class="sx-row" v-if="object[f]">
                                <div class="sx-label">{{ labels[f] }}</div>
                                <div class="sx-value">{{object[f]?.name || object[f]?._label}}</div>
                            </div>
                        </template>
                
                        <div class="sx-row" v-if="object.funds.length">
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
                            <div class="sx-value" v-if="object.external_ids.length">
                                <span v-for="(eid, index) in object.external_ids" :key="index">
                                    <q-badge color="secondary">{{eid.type}}</q-badge>
                                    <a :href="eid.url" class="q-ml-sm">{{eid.eid}} <i class="far fa-external-link"></i></a>
                                </span>
                            </div>
                            <div class="sx-value" v-else>-</div>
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
                            <div class="sx-value" v-if="object.attachments.length">
                                <attachment-list :attachments="object.attachments"></attachment-list>
                            </div>
                            <div class="sx-value" v-else>
                                -
                            </div>
                        </div>
                    </div>
                </q-card>
                
                <div class="sx-object-section q-mt-lg">
                    <div class="sx-object-title">
                        <div class="left">
                            <i class="far fa-file-alt q-mr-sm"></i>
                            <div>Description</div>
                        </div>
                    </div>

                    <q-card style="white-space: pre-wrap;">
                        <div class="q-pa-lg fs-08 fw-400" v-if="object.description">{{ object.description }}</div>
                        <div class="q-pa-md fs-09" v-else>
                            <i class="fas fa-info-circle q-mr-xs"></i> No project description provided
                        </div>
                    </q-card>
            
                </div>

                <div class="sx-object-section q-mt-lg" v-if="parameters.length">
                    <div class="sx-object-title">
                        <div class="left">
                            <i class="far fa-sitemap q-mr-sm"></i>
                            <div>Ontological description</div>
                        </div>
                        <div class="sx-count">{{parameters.length}}</div>
                    </div>

                    <q-card class="q-pb-sm">
                        <div id="main-table" class="sx-table">
                            <template v-for="param in parameters" :key="param.name">
                                <div class="sx-row" v-if="!param.deleted || param.parameters?.length">
                                    <div class="sx-label">{{param.label}}</div>
                                    <div class="sx-value">
                                        <template v-if="param.parameters">
                                            <q-chip dense size="md" v-for="pval in param.parameters" :key="pval.id" class="q-px-sm fs-08">
                                                <a :href="serviceHref(param, pval)" class="onto-href" target="_blank" v-if="param.service">
                                                    <q-icon name="far fa-external-link q-mr-xs"></q-icon>
                                                    {{pval.label}}
                                                    <q-tooltip>Go to ontology</q-tooltip>
                                                </a>
                                                <span v-else>{{pval.label}}</span>
                                            </q-chip>
                                        </template>
                                        <template v-else>-</template>
                                    </div>
                                </div>
                            </template>
                        </div>
                    </q-card>
                </div>
            </div>
                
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
                                <template v-if="role && role.length">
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
                                </template>
                            </div>
                        </div>
                    </q-card>

                    <div class="sx-object-section">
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

        <div class="sx-object-section q-mt-lg" v-if="summary && summary['all'].experiments > 0">
            <div class="sx-object-title">
                <div class="left">
                    <img class="icon" :src="expIcon" alt="">
                    <div>Experiments</div>
                </div>
            </div>

            <q-card class="q-pa-sm">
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
        grid-template-columns: 140px auto;
    }

    .onto-href{
        text-decoration: none;
    }
</style>

<script>
import {ref, computed, toRefs, inject} from 'vue';
import axios from "axios";
import {format} from 'quasar'
const {capitalize} = format

import ProjectTree from "./ProjectTree";

import AttachmentList from "@screenx/core/components/AttachmentList";
import {hasKey} from "@screenx/core/utils";
import EventSubscribe from "@screenx/core/components/ObjectEventSubscribe";
//import AddAttachment from "@screenx/core/components/add/AddAttachment";

const icon = require("@screenx/core/assets/img/icons/project_icon_dark.svg");
const expIcon = require("@screenx/core/assets/img/icons/experiment_icon_dark.svg");
const expIconLight = require("@screenx/core/assets/img/icons/experiment_icon.svg");

export default {
    // components: {AddAttachment, ProjectTree},
    components: {AttachmentList, ProjectTree, EventSubscribe},

    props: ["cfg", "object", "editUrl", "labels"],

    setup(props){
        const {object, cfg} = toRefs(props);
        const experiments = ref(null);
        const stages = ["assay development", "primary assay", "secondary assay", "confirmatory assay", "counter screening assay", "other"];
        const projectFields = ['type', 'status', 'financing_model', 'created_by'];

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

        const parameters = computed(function(){
            if(!object.value.parameters){
                return [];
            }
            const params = [...(object.value.parameter_types || [])];
            params.sort((a, b)=>a.num - b.num);
            const name2idx = new Map();
            for(let i=0; i<params.length; i++){
                name2idx.set(params[i].name, i);
            }
            for(const p of object.value.parameters){
                if(!name2idx.has(p.name)){
                    params.push({
                        name: p.name, label: p.name.replace("_", " "),
                        parameters: [],
                    });
                    name2idx.set(p.name, params.length - 1);
                }
                const idx = name2idx.get(p.name);
                const param = params[idx];
                if(!hasKey(param, "parameters")){
                    param.parameters = [];
                }
                param.parameters.push(p);
            }
            return params;

        });

        function serviceHref(type, val){
            if(type.service == "ols" && val.iri){
                const iri = encodeURIComponent(encodeURIComponent(val.iri));
                return `https://www.ebi.ac.uk/ols4/ontologies/${val.ontology}/classes/${iri}`;
            }
            return "";
        }

        function projectHref(id){
            return cfg.value.urls.detail.replace("0000", id);
        }
        const user = inject("user");
        const subscribeDefault = computed(function(){
            const users = new Set(object.value.roles.map(r=>r.user.pk));
            return users.has(user.pk);
        });

        return {
            stages,
            summary,
            roles,
            hrefEdit,
            capitalize,
            icon, expIcon, expIconLight,
            projectFields, parameters, serviceHref, projectHref,
            subscribeDefault,
        }
    },

}
</script>