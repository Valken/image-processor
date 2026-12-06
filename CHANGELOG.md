# Changelog

## [0.3.0](https://github.com/Valken/image-processor/compare/v0.2.3...v0.3.0) (2026-12-06)


### Features

* api dynamodb state storage ([#28](https://github.com/Valken/image-processor/issues/28)) ([b499769](https://github.com/Valken/image-processor/commit/b499769e0e35b94edba76fd6edb4791bf756a718))
* process s3 put events from queue ([#26](https://github.com/Valken/image-processor/issues/26)) ([e74902a](https://github.com/Valken/image-processor/commit/e74902ab6f658dca53b63776f99582d5f43c8d07))

## [0.2.3](https://github.com/Valken/image-processor/compare/v0.2.2...v0.2.3) (2026-11-27)


### Bug Fixes

* Include libs/ in Lambda asset hash and add libs/common ([#22](https://github.com/Valken/image-processor/issues/22)) ([d00b75c](https://github.com/Valken/image-processor/commit/d00b75c05c07b264d6c2b68a940560571c7216d8))

## [0.2.2](https://github.com/Valken/image-processor/compare/v0.2.1...v0.2.2) (2026-11-25)


### Bug Fixes

* Keep uv.lock version in sync on release ([#19](https://github.com/Valken/image-processor/issues/19)) ([401a76f](https://github.com/Valken/image-processor/commit/401a76f8ed2d3709e53a074aa86c41e12299a1a6))
* Pin tooling versions and use them consistently ([#20](https://github.com/Valken/image-processor/issues/20)) ([d1ddd9f](https://github.com/Valken/image-processor/commit/d1ddd9f745fbe9f7b11603e6292f87a898e72b87))

## [0.2.1](https://github.com/Valken/image-processor/compare/v0.2.0...v0.2.1) (2026-11-25)


### Bug Fixes

* remove cfn output ([#16](https://github.com/Valken/image-processor/issues/16)) ([d77a021](https://github.com/Valken/image-processor/commit/d77a021eb07ca3c034a597c418a04ad528a40148))

## [0.2.0](https://github.com/Valken/image-processor/compare/v0.1.1...v0.2.0) (2026-11-24)


### Features

* Bundle Lambda handlers from uv workspace members ([#12](https://github.com/Valken/image-processor/issues/12)) ([c74d4c2](https://github.com/Valken/image-processor/commit/c74d4c26f7d83b5415021daef4183aeabeabc8e3))
* Move upload queue into the stateful infra stack ([#14](https://github.com/Valken/image-processor/issues/14)) ([4b7237a](https://github.com/Valken/image-processor/commit/4b7237abf01bccce900e8870ae7803286128c175))


### Bug Fixes

* Bump GitHub Actions to node24-runtime versions ([#10](https://github.com/Valken/image-processor/issues/10)) ([7749450](https://github.com/Valken/image-processor/commit/7749450d9d5835569877b979f3da9d89d934d899))

## [0.1.1](https://github.com/Valken/image-processor/compare/v0.1.0...v0.1.1) (2026-08-16)


### Bug Fixes

* Deploy all CDK stacks in workflow ([#8](https://github.com/Valken/image-processor/issues/8)) ([6315681](https://github.com/Valken/image-processor/commit/6315681bf25123fa9627a97b55d51bb9566d932f))

## [0.1.0](https://github.com/Valken/image-processor/compare/v0.1.0...v0.1.0) (2026-08-15)


### Features

* Capture S3 upload events in an SQS queue ([#7](https://github.com/Valken/image-processor/issues/7)) ([6460b9a](https://github.com/Valken/image-processor/commit/6460b9aa9c7904d82067f151a655de0f5c024f57))
* cloudfront distribution ([00818af](https://github.com/Valken/image-processor/commit/00818afc13a17417a78cfad4ff27802e55583fa2))
* infra stack for image storage in s3 ([524dde4](https://github.com/Valken/image-processor/commit/524dde43119bd15e2865888662ebcfd8e5f7bcb9))


### Miscellaneous Chores

* set initial release version ([d661846](https://github.com/Valken/image-processor/commit/d6618463ca5d9be88cb5052c52fae3956027eda9))
