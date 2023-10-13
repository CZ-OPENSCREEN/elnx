<template>
    <div class="sx-container notebook q-my-lg">
        <div>
            <h4 v-if="collection" class="q-my-sm">
                <i class="far fa-copy q-mr-sm"></i>
                {{ collection.name }}
            </h4>
            <h5 class="text-sx-dark-gray q-my-md">Project: {{project.name}}</h5>

            <!-- <div class="q-mt-md text-weight-bold">Funding: <a href="https://opvvv.msmt.cz/default.aspx">CZ.02.1.01/0.0/0.0/18_046/0016118</a></div> -->
            
            <div class="q-my-md q-pa-sm fs-11 bg-sx-light-gray flex items-center grid-gap-05" style="border-top: solid #d2d2d2 1px; border-bottom: solid #d2d2d2 1px;">
                <div class="text-weight-bold">
                    <i class="far fa-users"></i>
                    People
                </div>
                <div class="flex grid-gap-025">
                    <q-chip class="q-ma-none text-sx-white fs-08" size="sm" color="primary" v-for="r in project.roles">
                        <i v-if="r.role == 'supervisor'" class="far fa-user-crown q-mr-xs"></i>
                        {{ r.user.fullname }}
                    </q-chip>
                </div>
            </div>
        </div>
        
        <div v-if="!collection" class="q-my-sm q-px-md q-py-sm">
            <div class="sx-top">
                <div class="sx-title fs-12">
                    <i class="far fa-copy q-mr-sm"></i>
                    Collections
                    
                    <q-btn @click="addCollection" color="sx-green" size="sm" class="q-ml-sm" icon="fas fa-plus" round>
                        <q-tooltip>Add collection</q-tooltip>
                    </q-btn>
                </div>
                
            </div>
            
            <q-list>
                <q-item :key="c.pk" v-for="c in collections" tag="a" :href="c.url" class="flex items-center grid-gap-05 fw-500 collection">
                    <i class="far fa-copy"></i>
                    <q-item-section>
                        {{c.name}}
                    </q-item-section>
                </q-item>
            </q-list>
        </div>

        <div class="q-py-sm flex justify-between">
            
            <q-btn @click="addRecord = !addRecord" color="accent" icon="far fa-plus" size="md" rounded>
                <span class="q-pl-sm fs-11">Add record</span>
                <q-tooltip>Add record</q-tooltip>
            </q-btn>
            
            <div></div>

<!--     <div class="sx-container q-pa-lg notebook">
        <div class="flex justify-between items-end">
            <div>
                <div class="flex justify-between items-center">
                    <h3 v-if="collection" class="q-mb-sm">{{collection.pk}}: {{collection.name}}</h3>
                    <h3 v-else class="q-mb-sm">Project: {{project.name}}</h3>
                </div>
                <h5 v-if="collection" class="q-my-sm text-sx-dark-gray">Project: {{project.name}}</h5>
                <div v-if="project.funding" class="q-mt-lg text-weight-bold">Funding: <a href="https://opvvv.msmt.cz/default.aspx">CZ.02.1.01/0.0/0.0/18_046/0016118</a></div>
                
                <div class="q-my-md fs-11 flex items-center grid-gap-05">
                    <div class="text-weight-bold">
                        <i class="far fa-users"></i>
                        People
                    </div>
                    <div>
                        <q-chip v-for="p in ['Bartůněk, Petr', 'Škuta, Ctibor', 'Müller, Tomáš']" class="bg-sx-black text-sx-white">
                            <i class="far fa-user-crown q-mr-sm"></i>{{ p }}
                        </q-chip>
                    </div>
                </div>
            </div>
            <div>
                <q-btn @click="addCollection" color="accent" icon="far fa-plus" size="md" rounded>
                    <span class="q-pl-sm fs-11">Add collection</span>
                    <q-tooltip>Add collection</q-tooltip>
                </q-btn>
                <q-btn @click="addRecord = !addRecord" color="accent" icon="far fa-plus" size="md" rounded>
                    <span class="q-pl-sm fs-11">Add record</span>
                    <q-tooltip>Add record</q-tooltip>
                </q-btn>
            </div> -->
        </div>

        <template v-if="addRecord">
            <h4 class="q-mb-xs flex items-center">
                <q-icon name="fas fa-plus-circle q-mr-md" color="sx-green"></q-icon>
                <template v-if="addRecord===true">New record</template>
                <template v-else>Revise record</template>
            </h4>
            <q-card class="q-mb-lg q-pa-lg bg-sx-light-gray">
                <record-form
                    @cancel="addRecord=false" :revision="addRecord === true ? null : addRecord"
                    @added="entries.unshift($event); addRecord=false;"
                    :form="form" :project="project" :collection="collection"></record-form>
            </q-card>
        </template>
        
        <q-timeline color="accent" class="q-mt-xl">

          <q-timeline-entry
           v-for="e in entries"
            :title="e.latest.title"
            :subtitle="new Date(e.latest.created).toLocaleString()"
            icon="far fa-text"
          >
            <div class="entry-buttons flex items-center grid-gap-025">
                <!-- <q-btn color="sx-black" icon="far fa-history">
                    <div class="flex items-center sx-count bg-sx-white text-sx-black">3</div>
                    <q-tooltip>Show history</q-tooltip>
                </q-btn> -->
                <q-btn color="warning" icon="far fa-edit" @click="addRecord=e">
                    <q-tooltip>Edit record</q-tooltip>
                </q-btn>
                <!-- <q-btn color="sx-red"><q-icon name="far fa-trash-alt"></q-icon><q-tooltip>Delete record</q-tooltip></q-btn> -->
            </div>
            <div class="d-grid grid-gap-15" v-html="e.latest.text">
            </div>
            <div class="flex">
                <div>
                    <template  :key="f.id" v-for="f in e.latest.files">
                        <q-icon name="far fa-file"></q-icon>
                        <span>{{f.name}}</span>
                    </template>
                </div>

            </div>
          </q-timeline-entry>

        <!-- <q-timeline-entry heading>
            January, 2023
          </q-timeline-entry>
          <q-timeline-entry
            title="Protein gel"
            subtitle="January 22, 2023"
            icon="far fa-text"
          >
            <div class="entry-buttons flex items-center grid-gap-025">
                <q-btn color="sx-black"><q-icon name="far fa-history" class="q-mr-sm"></q-icon><div class="flex items-center sx-count bg-sx-white text-sx-black">3</div><q-tooltip>Show history</q-tooltip></q-btn>
                <q-btn color="warning"><q-icon name="far fa-edit"></q-icon><q-tooltip>Edit record</q-tooltip></q-btn>
                <q-btn color="sx-red"><q-icon name="far fa-trash-alt"></q-icon><q-tooltip>Delete record</q-tooltip></q-btn>
            </div>
            <div class="d-grid grid-gap-15">
              <div>
                  Gel electrophoresis of whey proteins obtained from raw and processed milk. Left panel: Native-PAGE. Lane A = raw milk; lane B = processed milk. Right panel: SDS-PAGE. Lane A = raw milk; lane B = processed milk; lane C = purified β -lactoglobulin (LG) and α -lactalbumin (LA) standard. Ten micrograms of the protein sample were loaded onto each lane. There was a marked decrease in 2 acidic proteins in processed milk on the native-PAGE. The acidic proteins were eluted from a transfer blot followed by amino acid sequencing and were subsequently identified as 2 isoforms of LG with first 20 residues as LIVTQTMKGLDIQKVAGTWY. The processed milk was purchased from a local market. M = Molecular weight marker. 
              </div>
              <div class="d-grid grid-md-col-2 grid-gap-1">
                  <img style="max-width: 100%" src="../assets/img/sample_box.png" alt="">
                  <img style="max-width: 100%" src="../assets/img/protein_gel.png" alt="">
              </div>
            </div>
          </q-timeline-entry>

          <q-timeline-entry
            title="Bacterial plates"
            subtitle="January 21, 2023"
            icon="far fa-text"
          >
            <div>
              <div>
                  Several methods are available to plate out cells. One technique is known as "streaking". In this technique, a drop of the culture on the end of a thin, sterile loop of wire, sometimes known as an inoculator, is streaked across the surface of the agar leaving organisms behind, a higher number at the beginning of the streak and a lower number at the end. At some point during a successful "streak", the number of organisms deposited will be such that distinct individual colonies will grow in that area which may be removed for further culturing, using another sterile loop.
              </div>
                <img class="q-mt-md" src="../assets/img/bact_plates.png" alt="">
            </div>
          </q-timeline-entry>

          <q-timeline-entry heading>
            February, 2023
          </q-timeline-entry>
          <q-timeline-entry
            title="Results"
            subtitle="February 22, 2023"
            icon="far fa-text"
          >
            <div>
              <div>
                  Statistical analysis of dose response activities of test compounds obtained in selective NR
                    reporter assays. Potency (EC50/IC50) is expressed in nM. Efficacy is expressed as % of the
                    maximal activity obtained with reference compound. n.a. – not active.
              </div>
              <img src="../assets/img/notebook_results_table.png" alt="">
            </div>
          </q-timeline-entry>

          <q-timeline-entry
            title="Nuclear receptor cell-based luciferase reporter assay"
            subtitle="February 21, 2023"
            icon="far fa-text"
          >
            <div>
              <div>
                  Transcription response of NRs to test compounds was evaluated using a panel of selective
                    U2OS reporter assays [1]. In these assays, either clonal stable cell lines were used or U2OS cells
                    were transiently transfected with the expression vector encoding for the chimeric Gal4-DBD/NRLBD receptor and the luciferase reporter vector. Cells were propagated in a monolayer in phenol
                    red-free DMEM supplemented with 10% fetal bovine serum, 2 mM Glutamax and
                    penicillin/streptomycin (Thermo Fisher Scientific, MA, USA) and incubated in a 5% CO2
                    humidified atmosphere at 37°C. 24h before the experiment, the growth medium was changed for
                    phenol red-free DMEM supplemented with 4% Fetal Bovine Serum, Charcoal/Dextran Treated
                    (Biosera, France) and 2 mM Glutamax (starvation medium). Cells were harvested, counted and
                    seeded to cell culture-treated, white, solid 384-well plates (Corning Inc., NY, USA) at 7 000 or
                    12 000 cells/well in 20 µl of total media volume as shown in Table 2.
              </div>
                <img src="../assets/img/notebook_assays_table.png" alt="">
            </div>
          </q-timeline-entry>

          <q-timeline-entry heading>
            November, 2022
          </q-timeline-entry>

          <q-timeline-entry
            title="Nuclear receptor ligands"
            subtitle="November 22, 2023"
            color="sx-blue"
            icon="far fa-file-excel"
          >
            <div>
              <a href="">Nuclear Receptors - Ligands.xlsx</a>
            </div>
          </q-timeline-entry>

          <q-timeline-entry
            title="NR profiling Report"
            subtitle="November 22, 2023"
            icon="far fa-file-pdf"
            color="sx-red"
          >
            <div>
                <embed :src="pdfLink.default" width="100%" height="500" type="application/pdf">

            </div>
          </q-timeline-entry>

          <q-timeline-entry
            title="Project background"
            subtitle="November 22, 2023"
            color="orange"
            icon="far fa-text"
          >
            <div class="d-grid grid-gap-1">
              <div>
                  Human genome encodes 48 nuclear receptors (NRs), evolutionarily and functionally related
                  transcription factors regulating a broad variety of physiological functions. The family includes
                  receptors for steroid hormones, thyroid hormone, retinoids, hem, oxysterols and various lipids.
                  The regulation of transcription by NRs is highly complex, but it shows a common trait: the activity
                  can be modulated by low-molecular-weight ligands, either naturally occurring ligands or
                  synthetic molecules. NRs control essential physiological, developmental, reproductive and
                  metabolic processes. In addition to their role in the physiology of healthy organism, NRs play a
                  role in pathophysiological processes including cancer, metabolic disorders, diabetes,
                  neurodegeneration, hematopoietic disorders, inflammation and autoimmune diseases.
                  To study the effects of small molecules on the transcriptional activity of different NRs, we
                  have developed unique technological platform consisting of a collection of selective luciferase
                  reporter assays created on the unified cellular background in U2OS osteosarcoma cells [1]. The
                  platform consists of two panels of reporter assays:
              </div>

                <div>
                    The first panel of luciferase reporter assays is based on chimeric NRs created by the
                    replacement of the N-terminally located DNA binding domain (DBD) by a DBD from the yeast
                    transcription factor Gal4. The chimeric Gal4-DBD/NR-LBD (LBD stands for ligand binding
                    domain) binds to multiple upstream activating sequences (UAS) in the promoter of the reporter
                    construct controlling the expression of the luciferase from the pGL4 reporter vector (Promega,
                    USA).
                </div>
                <div>
                    In the second panel of NR reporter assays, luciferase expression is controlled by NR response
                    elements-containing promoter, which is recognized by full-length) co-transfected to cells together
                    with the reporter vector. Luciferase reporter vectors were constructed using pGL4 reporter
                    vector system (Promega, USA). Due to the use of full-length cDNA and native response elements,
                    this reporter system provides more complex information about ligand-induced transactivation by
                    NRs compared to Gal4/UAS reporter system.
                </div>
            </div>
          </q-timeline-entry> -->
        </q-timeline>
    </div>
</template>

<style scoped>

    img{
        max-width: 100%;
    }

    .entry-buttons{
        position: absolute;
        top: 0px;
        right: 0px;
    }

    .collection + .collection {
        border-top: solid var(--sx-light-black) 1px;
    }

</style>


<script>
    import axios from "axios";
    import {ref, computed, toRefs, watch} from "vue";
    import {Dialog, Cookies} from "quasar";
    // import {QTimeline, QBtn, QEditor, QUploader, date} from "quasar";
    import {hasKey, keySort, urls} from "@screenx/core/utils";
    import RecordForm from "./RecordForm"
    
    // import DateTimeInput from "@screenx/core/components/forms/DateTimeInput";

    export default {
        components: {
            RecordForm,
        },
        props: ["initRecords", "project", "collection", "collections", "form"],
        // data: function (){
        //     return {
        //         entries: [],
        //         addRecord: false,
        //         editor: {
        //             "title": "Test record",
        //             "text": `Test compounds were diluted in DMSO and were transferred to cells using contact-free
        //                     acoustic transfer by ECHO 520 (Labcyte, Inc., USA) integrated in the fully automated robotic HTS
        //                     station Cell∷Explorer (Perkin Elmer).`},
        //         pdfLink : require('../assets/pdf/CZ-OPENSCREEN - NR profiling Report - Graphs.pdf')
        //     }
        // },
        setup(props){
            const {initRecords, project, collection} = toRefs(props);

            function addCollection(){
                Dialog.create({
                    title: "Add new collection",
                    prompt: {
                        model: "",
                        type: "text",
                        label: "Collection name",
                        isValid: val=>val.length > 2,
                    },
                    cancel: true,
                }).onOk(async function(name){
                    const fd = new FormData();
                    fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                    fd.set("name", name);
                    fd.set("project", project.value.pk);
                    if(collection.value){
                        fd.set("parent", collection.value.pk);
                    }
                    const res = (await axios.post(
                        await urls("notebook:add-collection"),
                        fd
                    )).data;
                    if(res.status){
                        window.location = res.object.url;
                    }
                });
            }
            
            return {
                entries: ref([...initRecords.value]), addRecord: ref(false), addCollection
            }
        },
        // methods: {
        //     saveEntry(){
        //         const timeStamp = Date.now()
        //         const formattedString = date.formatDate(timeStamp, 'MMMM DD, YYYY, H:mm')
        //         this.entries.unshift({'title': this.editor.title, 'text': this.editor.text, 'date': formattedString}); 
        //         this.addRecord = false;
        //         this.editor = {
        //             "title": "",
        //             "text": ""
        //         }

        //     }
        // }
    }
</script>