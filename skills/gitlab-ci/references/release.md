# Release jobs (rc build, retag on final)

Needs protected `v*` tags. Assumes the `workflow:` rules in SKILL.md, a `test` job, and `build`/`deploy` stages. Replace every `X.Y.Z`.

```yaml
.verify:                      # extend in every test/lint job
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH
    - if: $CI_COMMIT_TAG =~ /^v\d+\.\d+\.\d+-rc\.\d+$/

.docker:
  image: docker:X.Y.Z-cli
  services: ['docker:X.Y.Z-dind']
  interruptible: false
  before_script:
    - echo "$CI_REGISTRY_PASSWORD" | docker login -u "$CI_REGISTRY_USER" --password-stdin "$CI_REGISTRY"

build_rc_image:
  extends: .docker
  stage: build
  needs: [test]
  rules:
    - if: $CI_COMMIT_TAG =~ /^v\d+\.\d+\.\d+-rc\.\d+$/
  script:
    - docker build -t "$CI_REGISTRY_IMAGE:${CI_COMMIT_TAG#v}" .
    # scan here, before the push (skill `devsecops`)
    - docker push "$CI_REGISTRY_IMAGE:${CI_COMMIT_TAG#v}"

release_image:
  extends: .docker
  stage: build
  needs: []
  variables: { GIT_DEPTH: "0" }   # tags needed to find the rc
  rules:
    - if: $CI_COMMIT_TAG =~ /^v\d+\.\d+\.\d+$/
  script:
    - rc=$(git tag --points-at "$CI_COMMIT_SHA" --list "$CI_COMMIT_TAG-rc.*" --sort=-v:refname | head -n1)
    - test -n "$rc"   # fails: no rc tag on this commit
    - docker buildx imagetools create --prefer-index=false --tag "$CI_REGISTRY_IMAGE:${CI_COMMIT_TAG#v}" "$CI_REGISTRY_IMAGE:${rc#v}"
```
`deploy_staging` mirrors `deploy_prod` with `needs: [build_rc_image]` and the rc rule. Enable registry tag immutability so a tag can't be pushed twice (skill `docker`).
